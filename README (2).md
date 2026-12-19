# Yanımda AI — yayınlanabilir başlangıç sürümü

Bu depo, FastAPI tabanlı web uygulamasıdır. GitHub kodu saklar; uygulamayı internette çalıştırmak için Render gibi bir Python web sunucusuna dağıtmak gerekir. **Yalnızca GitHub'a yüklemek siteyi canlıya almaz.**

## Neler çalışır?

- Asya ve Emir karakterleri arasında geçiş
- Responsive, koyu premium arayüz
- Yazılı sohbet; OpenAI anahtarı tanımlandığında gerçek AI yanıtı
- API anahtarı yoksa bunun açıkça belirtildiği sınırlı demo yanıtları
- Tarayıcı destekliyorsa Türkçe mikrofonla konuşmayı metne çevirme
- Tarayıcı destekliyorsa yanıtları Türkçe seslendirme ve sesi durdurma
- Sohbet geçmişini karakter bazında kullanıcının kendi tarayıcısında saklama
- MP4/WebM dosyası seçerek video görünümünde oynatma (100 MB sınırı)
- Sağlık kontrolü (`/api/health`), istek doğrulama ve basit istek sınırı

## Yerelde çalıştırma (Windows)

1. Python 3.11 yükle.
2. ZIP'i çıkar; proje klasöründe PowerShell aç.
3. `py -m venv .venv`
4. `.venv\\Scripts\\Activate.ps1`
5. `pip install -r requirements.txt`
6. Gerçek AI sohbeti için PowerShell oturumunda API anahtarını tanımla: `$env:OPENAI_API_KEY="API_ANAHTARIN"`
7. `uvicorn app:app --reload`
8. Tarayıcıda `http://127.0.0.1:8000` adresini aç.

API anahtarı olmadan arayüz ve demo sohbet çalışır; bu, gerçek AI bağlantısı değildir. OpenAI API kullanımı ayrıca ücretlendirilir.

## GitHub Desktop ile yükleme

1. ZIP'i çıkar.
2. GitHub Desktop > **File > Add Local Repository** ile klasörü seç. İlk kez ekliyorsan **Create a repository** seç.
3. Commit mesajı yazıp **Commit to main** de.
4. **Publish repository** ile GitHub'a gönder.
5. `.env` dosyası veya API anahtarını hiçbir zaman GitHub'a ekleme.

## Render ile internette çalıştırma

1. Render hesabına gir ve **New + > Web Service** seç.
2. GitHub deponu bağla.
3. Root Directory boş kalsın (uygulama depo kökünde olmalı).
4. Build Command: `pip install -r requirements.txt`
5. Start Command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
6. Environment bölümünde `OPENAI_API_KEY` anahtarını ekle. `OPENAI_MODEL` varsayılanı `gpt-4.1-mini` olarak ayarlanmıştır.
7. Deploy tamamlandığında Render'ın verdiği `onrender.com` adresini aç.

`render.yaml` bu ayarların çoğunu Blueprint dağıtımında otomatik tanımlar. API anahtarı gizli ortam değişkeni olarak Render panelinden girilmelidir. Anahtarı GitHub'a, HTML/JavaScript dosyalarına veya ekran görüntülerine koyma.

## Gerçekçi avatar ve ses hakkında önemli sınırlar

Bu sürümdeki 3D karakter CSS ile çizilmiş stilize bir arayüz avatarıdır; fotogerçekçi 3D insan modeli değildir. Video modu, kullanıcının seçtiği MP4/WebM dosyasını oynatır; kendiliğinden video üretmez veya dudak senkronizasyonu yapmaz. Sesli özellikler tarayıcının yerleşik konuşma tanıma ve metin-ses motoruna bağlıdır; cihazdan cihaza kalite değişir. Fotogerçekçi avatar, gerçek zamanlı dudak senkronizasyonu ve doğal çift yönlü ses için ayrıca 3D model/streaming sağlayıcısı ve çoğunlukla ücretli servis gerekir.

## Kontrol

- Python sözdizimi: `python -m py_compile app.py`
- Sağlık endpoint'i: `GET /api/health`
- Sohbet endpoint'i: `POST /api/chat` (JSON: `{"message":"Merhaba","character":"asya","history":[]}`)

Render'daki ücretsiz servisler uykuya geçebilir ve kaynak/kullanım sınırları olabilir. Ücretsiz plan kesintisiz çalışma garantisi vermez.
