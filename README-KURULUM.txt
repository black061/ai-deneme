YANIMDA AI v3.1 - GROQ + SESLİ SOHBET + WEB ARAŞTIRMA + HABERLER

Bu paket mevcut koyu arayüzü koruyarak güncel haber alanı ve Yanımda AI markalamasını ekler.

GitHub ana dizininde:
- app.py dosyasını değiştir
- requirements.txt dosyasını değiştir
- static/index.html dosyasını değiştir
- static/app.js dosyasını değiştir
- static/style.css dosyasını değiştir

ÖNEMLİ: static klasörünün içindeki bu üç dosyanın konumu tam olarak böyle olmalı.
Kök dizindeki eski index.html, app.js ve style.css dosyalarını silebilirsin; uygulama /static altındakileri kullanır.

Render Environment:
GROQ_API_KEY = Groq Console'dan aldığın gizli anahtar
OPENAI_MODEL = openai/gpt-oss-120b (isteğe bağlı; varsayılan budur)

Kod Groq adresini doğrudan kullanır. OPENAI_API_KEY veya OPENAI_BASE_URL gerekmez.
API anahtarını GitHub'a koyma. Daha önce sohbet içinde paylaştığın OpenAI anahtarını iptal et.

Render Build:
pip install -r requirements.txt

Render Start:
uvicorn app:app --host 0.0.0.0 --port $PORT

Güncel haberler Google News RSS üzerinden alınır; haber başlıkları kaynak bağlantılarıyla gösterilir.
Bu ücretsiz, anahtarsız RSS erişimi garanti edilmiş bir SLA değildir; Google erişimi keserse haber akışı geçici olarak çalışmayabilir.
Haberlerde kaynak ve yayın zamanı gösterilir; yapay zekâ kaynakta olmayan ayrıntıları uydurmaması için yönlendirilmiştir.

Yayın sonrası kontrol:
https://ai-deneme.onrender.com/api/health
https://ai-deneme.onrender.com/api/news

/api/health içinde ai_mode=configured görünmesi anahtarın Render ortamında olduğunu gösterir.
Sohbeti ve haberleri ayrıca tarayıcıda test et.


SESLE SOHBET: Mikrofon düğmesine bas, konuş, ardından "Bitir ve gönder" düğmesine bas. Kayıt Groq Whisper ile Türkçe metne çevrilir; yanıt uygulamanın sesli yanıt ayarı açıksa okunur. Render ortamında GROQ_API_KEY bulunmalıdır.
