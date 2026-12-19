# Yanımda AI — başlangıç sürümü

Bu proje yeni bir web sitesi için çalışan bir başlangıç uygulamasıdır:
- Asya (kadın) ve Emir (erkek) karakter seçimi
- Yazılı sohbet
- Tarayıcı mikrofonuyla Türkçe konuşmayı yazıya çevirme (Web Speech API desteğine bağlı)
- Tarayıcı metin-ses özelliğiyle yanıtları sesli okuma
- OpenAI API anahtarı eklenirse gerçek AI yanıtları

## Windows'ta çalıştırma

1. Python 3.10+ kur.
2. ZIP'i klasöre çıkar ve o klasörde terminal aç.
3. Sanal ortam oluştur:
   `py -m venv .venv`
4. Etkinleştir:
   PowerShell: `.venv\Scripts\Activate.ps1`
   CMD: `.venv\Scripts\activate.bat`
5. Paketleri yükle:
   `pip install -r requirements.txt`
6. `.env.example` dosyasını `.env` olarak kopyala. `OPENAI_API_KEY` değerini kendi API anahtarınla doldur.
7. PowerShell'de anahtarı bu oturum için tanımla:
   `$env:OPENAI_API_KEY="sk-..."`
   İsteğe bağlı model:
   `$env:OPENAI_MODEL="gpt-4.1-mini"`
8. Başlat:
   `uvicorn app:app --reload`
9. Tarayıcıda `http://127.0.0.1:8000` aç.

## Önemli notlar
- API anahtarını asla HTML/JavaScript içine koyma; yalnızca sunucu ortam değişkeninde tut.
- Gerçek AI yanıtları API kullanımı ve ücretlendirme gerektirebilir.
- Mikrofon ve ses özellikleri tarayıcıya göre değişir. Yerel `localhost` genellikle güvenli bağlam sayılır.
- Bu sürümde karakter portreleri tasarım amaçlı yer tutucudur; fotogerçekçi animasyon, dudak senkronizasyonu ve sürekli canlı sesli diyalog henüz eklenmedi.
- Sohbet geçmişi şu an sunucuda kalıcı saklanmaz; sayfa oturumu içinde tarayıcı belleğinde tutulur.
