# Yanımda AI — Profesyonel başlangıç sürümü

## Özellikler
- Asya ve Emir karakter seçimi
- Premium koyu arayüz, masaüstü ve mobil uyum
- 3D-stil CSS avatar görünümü
- Video modu: kendi MP4/WebM avatar videonu cihazından seçip oynatabilirsin
- Tarayıcı mikrofonu ile konuşmayı yazıya çevirme (Chrome/Edge destek durumuna bağlı)
- Tarayıcı metin-ses (TTS) ile yanıtları sesli okuma
- OpenAI API anahtarı eklenirse AI sohbeti
- API anahtarı yoksa sınırlı demo sohbeti
- Sohbet geçmişi sayfa oturumu boyunca bellekte tutulur

## Windows'ta yerelde çalıştırma
1. Python 3.10+ yükle.
2. ZIP'i çıkarıp klasörde PowerShell aç.
3. `py -m venv .venv`
4. `.venv\Scripts\Activate.ps1`
5. `pip install -r requirements.txt`
6. İsteğe bağlı: `.env.example` dosyasını `.env` olarak kopyala. API anahtarını sunucu ortam değişkeni olarak tanımla:
   `$env:OPENAI_API_KEY="senin_api_anahtarin"`
7. `uvicorn app:app --reload`
8. `http://127.0.0.1:8000` adresini aç.

API anahtarı olmadan site arayüzü, video/3D modları ve mikrofon/ses özellikleri denenebilir; sohbetler demo yanıtları verir. Gerçek, bağlama duyarlı AI sohbeti için API anahtarı gerekir ve kullanım ücretli olabilir.

## GitHub + Render
- GitHub'da boş repo oluştur.
- ZIP'i çıkar, içindeki dosya ve `static` klasörünü repo köküne yükle.
- `.env` veya API anahtarını GitHub'a yükleme.
- Render > New > Web Service > GitHub deposunu seç.
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Environment Variables içine gerekirse `OPENAI_API_KEY` ekle.
- Ücretsiz hosting planlarının uykuya geçme, kaynak ve kullanım sınırları olabilir.

## Gerçekçilik hakkında dürüst not
3D görünüm bu sürümde CSS ile hazırlanmış stilize bir avatar prototipidir; gerçek bir 3D insan modeli değildir. Video modunda kullanıcı kendi avatar videosunu seçer; sistem otomatik fotogerçekçi konuşan video üretmez. Tarayıcı sesleri cihaz ve işletim sistemine göre değişir. Gerçek zamanlı doğal sesli AI, yüksek kaliteli avatar animasyonu ve dudak senkronizasyonu sonraki entegrasyon aşamasıdır.
