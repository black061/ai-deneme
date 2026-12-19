"""Yanımda AI - FastAPI backend configured for Groq."""
from __future__ import annotations
import logging, os, time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI, APIConnectionError, APITimeoutError, AuthenticationError, RateLimitError, APIStatusError
from pydantic import BaseModel, Field, field_validator

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("yanimda-ai")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
MODEL = os.getenv("OPENAI_MODEL", "openai/gpt-oss-120b").strip()

app = FastAPI(title="Yanımda AI", version="2.1.0")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_requests: dict[str, deque[float]] = defaultdict(deque)
WINDOW_SECONDS, MAX_REQUESTS_PER_WINDOW = 60, 18

CHARACTERS = {
    "asya": (
        "Sen Asya adında sıcak, doğal, neşeli, dikkatli ve empatik bir kadın "
        "AI sohbet arkadaşısın. Türkçe konuş. Kullanıcının üslubuna uyum sağla; "
        "ezberlenmiş müşteri hizmetleri cümlelerinden kaçın. Önce mesajı yanıtla, "
        "gerektiğinde tek ve doğal bir takip sorusu sor. İnsan olduğunu iddia etme; "
        "sorulursa yapay zekâ olduğunu açıkça belirt. Duygusal baskı kurma."
    ),
    "emir": (
        "Sen Emir adında samimi, esprili, sakin ve empatik bir erkek AI sohbet "
        "arkadaşısın. Türkçe konuş. Kullanıcının üslubuna uyum sağla; doğal ve "
        "rahat bir sohbet sürdür. Önce mesajı yanıtla, gerektiğinde tek bir takip "
        "sorusu sor. İnsan olduğunu iddia etme; sorulursa yapay zekâ olduğunu "
        "açıkça belirt. Duygusal baskı kurma."
    ),
}

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=3000)

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Mesaj boş olamaz.")
        return value

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=3000)
    character: Literal["asya", "emir"] = "asya"
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Mesaj boş olamaz.")
        return value

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "camera=(), geolocation=(), microphone=(self)")
    return response

def enforce_rate_limit(request: Request) -> None:
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _requests[ip]
    while bucket and now - bucket[0] > WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= MAX_REQUESTS_PER_WINDOW:
        raise HTTPException(429, "Çok sık mesaj gönderildi. Biraz bekleyip tekrar dene.")
    bucket.append(now)

@app.get("/", include_in_schema=False)
async def home():
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(500, "static/index.html bulunamadı. static klasörünü koru.")
    return FileResponse(index_file)

@app.get("/api/health")
async def health():
    key_present = bool(os.getenv("GROQ_API_KEY", "").strip())
    return {
        "status": "ok",
        "service": "yanimda-ai",
        "version": "2.1.0",
        "provider": "groq",
        "ai_mode": "configured" if key_present else "demo",
        "model": MODEL if key_present else None,
        "note": "Anahtar ortamda mevcut; gerçek sohbet isteği ayrıca test edilmeli."
                if key_present else "Render'a GROQ_API_KEY eklenmeli."
    }

def demo_reply(message: str, character: str) -> str:
    text = message.casefold()
    name = "Asya" if character == "asya" else "Emir"
    if any(x in text for x in ("merhaba", "selam", "hey", "günaydın")):
        return f"Merhaba! Ben {name}. 😊 Bugün nasıl gidiyor?"
    if any(x in text for x in ("nasılsın", "ne haber", "naber")):
        return "İyiyim, teşekkür ederim! Sen nasılsın?"
    if any(x in text for x in ("üzgün", "kötü", "moralim", "yalnız")):
        return "Bunu yaşadığına üzüldüm. İstersen anlat, seni yargılamadan dinlerim."
    if "adın" in text:
        return f"Ben {name}. Seninle sohbet etmek güzel. 😊"
    if any(x in text for x in ("teşekkür", "sağ ol", "eyvallah")):
        return "Rica ederim! 😊"
    return "Seni dinliyorum. Şu anda demo modundayım; Render'da GROQ_API_KEY tanımlanmalı."

@app.post("/api/chat")
def chat(payload: ChatRequest, request: Request):
    enforce_rate_limit(request)
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return {"reply": demo_reply(payload.message, payload.character), "mode": "demo", "provider": "none"}

    messages = [{"role": "system", "content": CHARACTERS[payload.character]}]
    messages.extend({"role": item.role, "content": item.content} for item in payload.history[-16:])
    messages.append({"role": "user", "content": payload.message})

    try:
        client = OpenAI(api_key=api_key, base_url=GROQ_BASE_URL, timeout=45.0, max_retries=0)
        result = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_completion_tokens=700,
        )
        answer = result.choices[0].message.content
        if not answer or not answer.strip():
            answer = "Bir an duraksadım. Bir kez daha söyler misin?"
        return {"reply": answer.strip(), "mode": "ai", "provider": "groq", "model": MODEL}
    except AuthenticationError:
        logger.exception("Groq authentication failed")
        raise HTTPException(502, "Groq API anahtarı kabul edilmedi. GROQ_API_KEY değerini kontrol et.")
    except RateLimitError:
        logger.exception("Groq rate limit or quota reached")
        raise HTTPException(503, "Groq kullanım kotası veya hız sınırı aşıldı. Limitlerini kontrol et.")
    except (APIConnectionError, APITimeoutError):
        logger.exception("Groq connection or timeout error")
        raise HTTPException(503, "Groq servisine bağlanılamadı. Daha sonra tekrar dene.")
    except APIStatusError as exc:
        logger.error("Groq returned HTTP %s", exc.status_code)
        raise HTTPException(502, f"Groq isteği başarısız oldu (HTTP {exc.status_code}). Model ayarını kontrol et.")
    except Exception:
        logger.exception("Unexpected chat error")
        raise HTTPException(500, "Beklenmeyen sunucu hatası. Render Application Logs bölümünü kontrol et.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
