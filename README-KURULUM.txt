YANIMDA AI - GROQ BACKEND

Bu paket backend dosyalarını değiştirir. GitHub deposundaki mevcut static/ klasörünü SİLMEYİN.

Dosyalar:
- app.py
- requirements.txt
- .python-version

Render > ai-deneme Web Service > Environment:
GROQ_API_KEY = Groq Console'dan aldığın gizli anahtar
OPENAI_MODEL = openai/gpt-oss-120b

Kod Groq adresini kendisi kullanır: https://api.groq.com/openai/v1
OPENAI_BASE_URL değişkeni eklemek zorunlu değildir.

Build Command: pip install -r requirements.txt
Start Command: uvicorn app:app --host 0.0.0.0 --port $PORT

Üç dosyayı GitHub ana dizinindeki karşılıklarıyla değiştir; static/ klasörünü koru.
Commit + Push yap. Render deploy bitince /api/health adresini kontrol et.
ai_mode=configured yalnızca anahtarın ortamda bulunduğunu gösterir; sohbeti ayrıca dene.

API anahtarını GitHub'a veya sohbet mesajına koyma.
