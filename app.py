"""Yanımda AI - deploy-ready FastAPI application."""
from __future__ import annotations

import os
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Yanımda AI", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Lightweight per-process abuse protection. For a larger multi-instance service,
# replace this with a shared Redis limiter.
_requests: dict[str, deque[float]] = defaultdict(deque)
WINDOW_SECONDS = 60
MAX_REQUESTS_PER_WINDOW = 18


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=3000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=3000)
    character: Literal["asya", "emir"] = "asya"
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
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
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _requests[client_ip]
    while bucket and now - bucket[0] > WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= MAX_REQUESTS_PER_WINDOW:
        raise HTTPException(status_code=429, detail="Çok sık mesaj gönderildi. Biraz bekleyip tekrar dene.")
    bucket.append(now)


@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "service": "yanimda-ai",
        "ai_mode": "connected" if os.getenv("OPENAI_API_KEY") else "demo",
    }


@app.post("/api/chat")
def chat(payload: ChatRequest, request: Request):
    enforce_rate_limit(request)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return {"reply": demo_reply(payload.message, payload.character), "mode": "demo"}

    try:
        from openai import OpenAI

        character_prompt = {
            "asya": (
                "Asya adında, sıcak, doğal, neşeli, dikkatli ve empatik bir kadın AI sohbet arkadaşısın. "
                "Kendine özgü, canlı ama abartısız bir üslubun olsun."
            ),
            "emir": (
                "Emir adında, samimi, esprili, sakin ve empatik bir erkek AI sohbet arkadaşısın. "
                "Kendine özgü, doğal ve rahat bir üslubun olsun."
            ),
        }[payload.character]
        system_prompt = (
            f"{character_prompt} Türkçe konuş; kullanıcının diline ve mesajının uzunluğuna uyum sağla. "
            "Ezberlenmiş müşteri hizmetleri cümlelerinden kaçın. Önce söyleneni gerçekten yanıtla, "
            "gerektiğinde tek ve doğal bir takip sorusu sor. Kullanıcı açıkça istemedikçe uzun listeler yapma. "
            "İnsan olduğunu iddia etme; sorulursa bir yapay zekâ olduğunu açıkça belirt. "
            "Kullanıcıyı gerçek insan ilişkilerinden uzaklaştırma, kıskançlık/baskı/bağımlılık oluşturma. "
            "Tehlikeli veya yüksek riskli konularda güvenli ve ölçülü davran."
        )
        messages = [{"role": "system", "content": system_prompt}]
        # Only the most recent, schema-validated turns are sent to the model.
        for item in payload.history[-16:]:
            messages.append({"role": item.role, "content": item.content[:3000]})
        messages.append({"role": "user", "content": payload.message})

        client = OpenAI(api_key=api_key, timeout=45.0, max_retries=1)
        result = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            messages=messages,
            temperature=0.8,
            max_completion_tokens=650,
        )
        answer = result.choices[0].message.content
        if not answer:
            answer = "Bir an duraksadım. Bir kez daha söyler misin?"
        return {"reply": answer.strip(), "mode": "ai"}
    except Exception as exc:
        # Keep secrets/provider details out of the browser response and logs.
        print(f"AI provider error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=502,
            detail="Yapay zekâ servisine şu anda ulaşılamıyor. Sunucu API anahtarını ve model ayarını kontrol et.",
        ) from exc


def demo_reply(message: str, character: str) -> str:
    text = message.casefold()
    name = "Asya" if character == "asya" else "Emir"
    if any(word in text for word in ("merhaba", "selam", "hey", "günaydın", "iyi akşamlar")):
        return f"Merhaba! Ben {name}. 😊 Burada olman güzel. Bugün nasıl gidiyor?"
    if any(word in text for word in ("nasılsın", "ne haber", "naber")):
        return "İyiyim, teşekkür ederim! Sen nasılsın, bugün neler yaptın?"
    if any(word in text for word in ("üzgün", "kötü", "moralim", "yalnız", "zor bir gün")):
        return "Bunu yaşadığına üzüldüm. İstersen anlat, seni yargılamadan dinlerim. Bugün seni en çok ne yordu?"
    if "adın" in text:
        return f"Ben {name}. Seninle sohbet etmek için buradayım. 😊"
    if any(word in text for word in ("teşekkür", "sağ ol", "eyvallah")):
        return "Ne demek, memnun oldum. 😊 Sohbete devam etmek istersen buradayım."
    return "Seni dinliyorum. Biraz daha anlatır mısın? Demo modundayım; gerçek ve bağlama duyarlı sohbet için Render ayarlarına OpenAI API anahtarı eklenmeli."


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
