import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from openai import OpenAI

BASE = Path(__file__).parent
app = FastAPI(title="Yanımda AI")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

class ChatRequest(BaseModel):
    message: str
    character: str = "female"
    history: list[dict] = []

@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")

@app.post("/api/chat")
def chat(req: ChatRequest):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {"reply": "Site arayüzü hazır. Gerçek AI sohbetini etkinleştirmek için sunucuda OPENAI_API_KEY ayarlaman gerekiyor."}
    client = OpenAI(api_key=api_key)
    persona = (
        "Sen sıcak, doğal, saygılı ve gerçekçi konuşan bir kadın sanal arkadaşsın."
        if req.character == "female"
        else "Sen sıcak, doğal, saygılı ve gerçekçi konuşan bir erkek sanal arkadaşsın."
    )
    instructions = (
        persona
        + " Türkçe konuş. Kısa ve doğal cevaplar ver; gerektiğinde soru sorarak sohbeti sürdür. "
          "İnsan olduğunu iddia etme; bir yapay zekâ olduğunu gerektiğinde dürüstçe belirt. "
          "Kullanıcıya baskı yapma, bağımlılık teşvik etme veya gerçek ilişkilerin yerini aldığını söyleme."
    )
    messages = [{"role": "system", "content": instructions}]
    for item in req.history[-12:]:
        role = item.get("role")
        content = item.get("content")
        if role in ("user", "assistant") and isinstance(content, str):
            messages.append({"role": role, "content": content[:4000]})
    messages.append({"role": "user", "content": req.message[:4000]})
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        messages=messages,
        temperature=0.8,
    )
    return {"reply": response.choices[0].message.content or "Bir an duraksadım, tekrar söyler misin?"}
