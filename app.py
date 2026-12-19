import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE = Path(__file__).parent
app = FastAPI(title="Yanımda AI")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

class ChatRequest(BaseModel):
    message: str
    character: str = "asya"
    history: list[dict] = []

@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")

@app.get("/api/health")
def health():
    return {"status": "ok", "ai_connected": bool(os.getenv("OPENAI_API_KEY"))}

@app.post("/api/chat")
def chat(req: ChatRequest):
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return {"reply": demo_reply(req.message, req.character), "mode": "demo"}
    try:
        from openai import OpenAI
        client = OpenAI(api_key=key)
        who = "Asya, sıcak, doğal, neşeli ve empatik bir kadın AI arkadaş" if req.character == "asya" else "Emir, samimi, esprili ve empatik bir erkek AI arkadaş"
        system = (
            f"Sen {who}sın. Türkçe konuş. Doğal, kısa ve akıcı yanıtlar ver; "
            "konuşmayı gerektiğinde nazik sorularla sürdür. İnsan olduğunu iddia etme; "
            "bir yapay zekâ olduğunu sorulursa açıkça söyle. Kullanıcıyı gerçek insan ilişkilerinden "
            "uzaklaştırma, bağımlılık veya baskı oluşturma. Cinsel içerik üretme."
        )
        messages = [{"role":"system","content":system}]
        for item in req.history[-16:]:
            if item.get("role") in ("user","assistant") and isinstance(item.get("content"), str):
                messages.append({"role":item["role"],"content":item["content"][:3000]})
        messages.append({"role":"user","content":req.message[:3000]})
        model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        result = client.chat.completions.create(model=model, messages=messages, temperature=0.85)
        return {"reply": result.choices[0].message.content or "Bir an duraksadım, tekrar söyler misin?", "mode":"ai"}
    except Exception:
        return {"reply":"Şu anda AI servisine bağlanamadım. API anahtarını ve sunucu ayarlarını kontrol edebilir misin?", "mode":"error"}

def demo_reply(message, character):
    m = message.lower()
    name = "Asya" if character == "asya" else "Emir"
    if any(x in m for x in ["merhaba","selam","hey","günaydın"]):
        return f"Merhaba! 😊 Burada olman güzel. Bugün nasıl gidiyor?"
    if any(x in m for x in ["nasılsın","ne haber"]):
        return "İyiyim, teşekkür ederim! Senin günün nasıl geçiyor? Anlatmak istersen dinliyorum. 🙂"
    if any(x in m for x in ["üzgün","kötü","moralim"]):
        return "Bunu yaşaman zor olmalı. İstersen neler olduğunu anlat; seni yargılamadan dinlerim."
    if "adın" in m:
        return f"Ben {name}. Seninle sohbet etmek için buradayım. 😊"
    return "Anladım. Biraz daha anlatır mısın? Seni daha iyi anlamak ve sohbetimizi sürdürmek isterim. 😊"

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
