
"""Yanımda AI - Production-ready FastAPI backend."""

from __future__ import annotations

import logging
import os
import time

from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI
from pydantic import BaseModel, Field, field_validator

# --------------------------------------------------
# AYARLAR
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("yanimda-ai")

app = FastAPI(
    title="Yanımda AI",
    description="AI arkadaş sohbet platformu",
    version="2.0.0"
)

if not STATIC_DIR.exists():
    raise RuntimeError("static klasörü bulunamadı!")

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)

MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
WINDOW_SECONDS = 60
MAX_REQUESTS = 18

requests_by_ip: dict[str, deque] = defaultdict(deque)

# --------------------------------------------------
# KARAKTERLER
# --------------------------------------------------

CHARACTERS = {
    "asya": """
    Sen Asya adında bir kadın AI sohbet arkadaşısın.
    Sıcak, doğal, samimi, neşeli ve empatik konuş.
    Sohbeti ezberlenmiş cümlelerle sürdürme.
    Kullanıcının söylediklerini dikkatle takip et.
    Gerektiğinde espri yap ve doğal tepkiler ver.
    Türkçe konuş.
    """,

    "emir": """
    Sen Emir adında bir erkek AI sohbet arkadaşısın.
    Samimi, rahat, esprili, anlayışlı ve doğal konuş.
    Kullanıcının söylediklerini dikkatle takip et.
    Gerektiğinde espri yap ve doğal tepkiler ver.
    Türkçe konuş.
    """
}


# --------------------------------------------------
# VERİ MODELLERİ
# --------------------------------------------------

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
    history: list[ChatMessage] = Field(
        default_factory=list,
        max_length=20
    )

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Mesaj boş olamaz.")
        return value


# --------------------------------------------------
# GÜVENLİK
# --------------------------------------------------

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    return response


def enforce_rate_limit(request: Request):
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()

    bucket = requests_by_ip[ip]

    while bucket and now - bucket[0] > WINDOW_SECONDS:
        bucket.popleft()

    if len(bucket) >= MAX_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail="Çok fazla mesaj gönderdin. Biraz bekle."
        )

    bucket.append(now)


# --------------------------------------------------
# ANA SAYFA
# --------------------------------------------------

@app.get("/", include_in_schema=False)
async def home():
    index_file = STATIC_DIR / "index.html"

    if not index_file.exists():
        raise HTTPException(
            status_code=500,
            detail="Ana sayfa dosyası bulunamadı."
        )

    return FileResponse(index_file)


# --------------------------------------------------
# SAĞLIK KONTROLÜ
# --------------------------------------------------

@app.get("/api/health")
async def health():
    api_key = os.getenv("OPENAI_API_KEY", "").strip()

    return {
        "status": "ok",
        "service": "yanimda-ai",
        "version": "2.0.0",
        "ai_mode": "connected" if api_key else "demo",
        "model": MODEL if api_key else None
    }


# --------------------------------------------------
# DEMO CEVAPLARI
# --------------------------------------------------

def demo_reply(message: str, character: str) -> str:
    text = message.casefold()
    name = "Asya" if character == "asya" else "Emir"

    if any(x in text for x in ["merhaba", "selam", "hey"]):
        return f"Merhaba! Ben {name}. 😊 Bugün nasıl gidiyor?"

    if any(x in text for x in ["nasılsın", "naber", "ne haber"]):
        return "İyiyim, teşekkür ederim! Sen nasılsın?"

    if any(x in text for x in ["üzgün", "yalnız", "moralim bozuk"]):
        return "Bunu duyduğuma üzüldüm. İstersen anlat, seni dinliyorum."

    if "adın" in text:
        return f"Ben {name}. Seninle sohbet etmek güzel. 😊"

    if any(x in text for x in ["teşekkür", "sağ ol"]):
        return "Rica ederim! 😊"

    return (
        "Seni dinliyorum. Biraz daha anlatır mısın? "
        "Şu anda demo modundayım; gerçek AI sohbeti için "
        "sunucu API anahtarı gerekiyor."
    )


# --------------------------------------------------
# OPENAI SOHBET
# --------------------------------------------------

@app.post("/api/chat")
def chat(payload: ChatRequest, request: Request):

    enforce_rate_limit(request)

    api_key = os.getenv("OPENAI_API_KEY", "").strip()

    # API anahtarı yoksa demo modu
    if not api_key:
        return {
            "reply": demo_reply(
                payload.message,
                payload.character
            ),
            "mode": "demo"
        }

    messages = [
        {
            "role": "system",
            "content": (
                CHARACTERS[payload.character]
                + """
                Kullanıcının diline ve sohbet tarzına uyum sağla.
                Doğal ve akıcı Türkçe kullan.
                Gereksiz uzun cevaplar verme.
                Önce kullanıcının sorusunu cevapla.
                Gerektiğinde tek bir takip sorusu sor.
                İnsan olduğunu iddia etme.
                Bir yapay zekâ olduğunu sorulursa açıkça belirt.
                Kullanıcı üzerinde duygusal baskı oluşturma.
                """
            )
        }
    ]

    for item in payload.history[-16:]:
        messages.append({
            "role": item.role,
            "content": item.content
        })

    messages.append({
        "role": "user",
        "content": payload.message
    })

    try:
        client = OpenAI(
            api_key=api_key,
            timeout=45.0,
            max_retries=1
        )

        result = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.8,
            max_completion_tokens=650
        )

        answer = result.choices[0].message.content

        if not answer or not answer.strip():
            answer = "Bir an duraksadım. Tekrar söyler misin?"

        return {
            "reply": answer.strip(),
            "mode": "ai"
        }

    except Exception as exc:
        logger.error(
            "OpenAI request failed: %s",
            type(exc).__name__
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "AI servisine ulaşılamadı. "
                "API anahtarını, ödeme durumunu ve model ayarını kontrol et."
            )
        )


# --------------------------------------------------
# SUNUCU
# --------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000"))
    )
