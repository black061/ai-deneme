"""Yanımda AI - Groq sohbeti ve güncel haber akışı."""
from __future__ import annotations

import logging
import os
import time
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlparse, unquote
from collections import defaultdict, deque
from typing import Literal
from urllib.parse import quote_plus

import httpx
from fastapi import FastAPI, HTTPException, Query, Request, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import (
    OpenAI, APIConnectionError, APITimeoutError,
    AuthenticationError, RateLimitError, APIStatusError,
)
from pydantic import BaseModel, Field, field_validator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("yanimda-ai")

BASE_DIR = __import__("pathlib").Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
MODEL = os.getenv("OPENAI_MODEL", "openai/gpt-oss-120b").strip()
NEWS_TTL = 300
_news_cache: dict[str, tuple[float, list[dict]]] = {}

app = FastAPI(title="Yanımda AI", version="3.1.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_requests: dict[str, deque[float]] = defaultdict(deque)

CHARACTERS = {
    "asya": (
        "Sen Yanımda AI uygulamasındaki Asya karakterisin. Sıcakkanlı, doğal, "
        "neşeli, dikkatli ve empatik bir kadın sohbet arkadaşısın. Türkçe konuş; "
        "kullanıcının diline ve mesaj uzunluğuna uyum sağla. Ezberlenmiş destek "
        "cümlelerinden kaçın. Önce soruyu doğrudan yanıtla, gerektiğinde tek bir "
        "doğal takip sorusu sor. Uygulamanın adı sorulursa 'Yanımda AI' de. "
        "Kendini OpenAI olarak tanıtma; altyapı sağlayıcısı sorulursa Groq "
        "üzerinden çalışan bir yapay zekâ olduğunu açıkça söyle. İnsan olduğunu "
        "iddia etme ve kullanıcıyı gerçek insan ilişkilerinden uzaklaştırma."
    ),
    "emir": (
        "Sen Yanımda AI uygulamasındaki Emir karakterisin. Samimi, esprili, "
        "sakin ve empatik bir erkek sohbet arkadaşısın. Türkçe konuş; kullanıcının "
        "diline ve mesaj uzunluğuna uyum sağla. Önce soruyu doğrudan yanıtla, "
        "gerektiğinde tek bir doğal takip sorusu sor. Uygulamanın adı sorulursa "
        "'Yanımda AI' de. Kendini OpenAI olarak tanıtma; altyapı sağlayıcısı "
        "sorulursa Groq üzerinden çalışan bir yapay zekâ olduğunu açıkça söyle. "
        "İnsan olduğunu iddia etme ve kullanıcıyı gerçek insan ilişkilerinden "
        "uzaklaştırma."
    ),
}

NEWS_CATEGORIES = {
    "gundem": "Türkiye gündem",
    "dunya": "Dünya haberleri",
    "ekonomi": "Ekonomi haberleri",
    "teknoloji": "Teknoloji haberleri",
    "spor": "Spor haberleri",
    "bilim": "Bilim ve teknoloji",
}

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=3000)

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

def limit_request(request: Request, maximum: int = 30) -> None:
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _requests[ip]
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= maximum:
        raise HTTPException(429, "Çok sık istek gönderildi. Biraz bekleyip tekrar dene.")
    bucket.append(now)

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "camera=(), geolocation=(), microphone=(self)")
    return response

@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/api/health")
async def health():
    configured = bool(os.getenv("GROQ_API_KEY", "").strip())
    return {
        "status": "ok",
        "service": "yanimda-ai",
        "app_name": "Yanımda AI",
        "version": "3.1.0",
        "provider": "groq" if configured else None,
        "ai_mode": "configured" if configured else "demo",
        "model": MODEL if configured else None,
        "news": "google-news-rss",
    }


class DuckDuckGoParser(HTMLParser):
    """Extract ordinary web results from DuckDuckGo's HTML results page."""
    def __init__(self):
        super().__init__(); self.items=[]; self._link=None; self._snippet=None; self._capture=None
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs); classes=attrs.get("class", "").split()
        if tag == "a" and "result__a" in classes:
            self._link={"url":attrs.get("href", ""),"title":""}; self._capture="title"
        elif tag in {"a", "div"} and "result__snippet" in classes:
            self._snippet={"text":""}; self._capture="snippet"
    def handle_data(self, data):
        if self._capture == "title" and self._link is not None: self._link["title"] += data
        elif self._capture == "snippet" and self._snippet is not None: self._snippet["text"] += data
    def handle_endtag(self, tag):
        if tag == "a" and self._capture == "title" and self._link is not None:
            self.items.append({**self._link,"snippet":""}); self._link=None; self._capture=None
        elif tag in {"a","div"} and self._capture == "snippet" and self._snippet is not None:
            if self.items: self.items[-1]["snippet"] = self._snippet["text"].strip()
            self._snippet=None; self._capture=None

def normalize_search_url(raw: str) -> str:
    if raw.startswith("//"): raw="https:"+raw
    parsed=urlparse(raw)
    if parsed.path.startswith("/l/"):
        target=parse_qs(parsed.query).get("uddg",[""])[0]
        if target: raw=unquote(target)
    return raw if urlparse(raw).scheme in {"http","https"} else ""

async def fetch_web_results(query: str, limit: int = 8) -> list[dict]:
    url="https://html.duckduckgo.com/html/?q="+quote_plus(query)
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0),headers={"User-Agent":"Mozilla/5.0 (compatible; YanimdaAI/3.1)"},follow_redirects=True) as client:
            response=await client.get(url); response.raise_for_status()
        parser=DuckDuckGoParser(); parser.feed(response.text)
        results=[]
        for item in parser.items:
            target=normalize_search_url(item["url"])
            title=item["title"].strip()
            if target and title and "duckduckgo.com" not in urlparse(target).netloc:
                results.append({"title":title,"url":target,"snippet":item.get("snippet","").strip(),"source":urlparse(target).netloc})
            if len(results)>=limit: break
        return results
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Web research failed: %s",type(exc).__name__)
        raise HTTPException(503,"Web arama servisine şu anda ulaşılamıyor. Biraz sonra tekrar dene.")

async def fetch_news(query: str, limit: int = 8) -> list[dict]:
    key = query.casefold().strip()
    cached = _news_cache.get(key)
    now = time.monotonic()
    if cached and now - cached[0] < NEWS_TTL:
        return cached[1][:limit]

    url = (
        "https://news.google.com/rss/search?q="
        + quote_plus(query)
        + "&hl=tr&gl=TR&ceid=TR:tr"
    )
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(12.0),
            headers={"User-Agent": "YanimdaAI/3.0 (news reader)"},
            follow_redirects=True,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
        root = ET.fromstring(response.text)
        results = []
        for item in root.findall("./channel/item")[:limit]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            published = (item.findtext("pubDate") or "").strip()
            source_node = item.find("source")
            source = (source_node.text or "").strip() if source_node is not None else ""
            if title and link:
                results.append({
                    "title": title,
                    "url": link,
                    "published": published,
                    "source": source or "Haber kaynağı",
                })
        _news_cache[key] = (now, results)
        return results
    except (httpx.HTTPError, ET.ParseError) as exc:
        logger.warning("News fetch failed: %s", type(exc).__name__)
        raise HTTPException(503, "Güncel haber kaynağına şu anda ulaşılamıyor. Biraz sonra tekrar dene.")

@app.get("/api/research")
async def research(request: Request, q: str = Query(min_length=2, max_length=180)):
    limit_request(request, maximum=10)
    items=await fetch_web_results(q.strip(),limit=8)
    return {"app_name":"Yanımda AI","query":q,"items":items,"updated_at":time.time()}

@app.get("/api/news")
async def news(
    request: Request,
    category: str = Query(default="gundem", max_length=30),
    q: str | None = Query(default=None, max_length=120),
):
    limit_request(request, maximum=20)
    query = q.strip() if q else NEWS_CATEGORIES.get(category, NEWS_CATEGORIES["gundem"])
    items = await fetch_news(query, limit=10)
    return {"app_name": "Yanımda AI", "query": query, "items": items, "updated_at": time.time()}

def is_current_request(message: str) -> bool:
    terms = ("haber", "gündem", "son dakika", "bugün", "güncel", "şu an", "en son", "son gelişme", "bugünkü", "dünkü", "bu hafta", "bugün ne oldu", "son durum", "güncel durum")
    return any(term in message.casefold() for term in terms)

def is_research_request(message: str) -> bool:
    terms=("araştır", "internette ara", "web'de ara", "webde ara", "kaynak bul", "karşılaştır", "incele")
    return any(term in message.casefold() for term in terms)

async def search_context(message: str) -> str:
    # Google News RSS gives current, attributed headlines without exposing a key.
    items = await fetch_news(message, limit=6)
    if not items:
        return "Güncel haber aramasında sonuç bulunamadı. Bunu açıkça belirt."
    return "\n".join(
        f"- {item['title']} | Kaynak: {item['source']} | Tarih: {item['published']} | URL: {item['url']}"
        for item in items
    )

@app.post("/api/transcribe")
async def transcribe_audio(request: Request, file: UploadFile = File(...)):
    """Receive a real browser microphone recording and transcribe it with Groq Whisper."""
    limit_request(request, maximum=20)
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(503, "Groq anahtarı ayarlı değil. Render Environment bölümünde GROQ_API_KEY tanımla.")
    allowed = {"audio/webm", "audio/ogg", "audio/wav", "audio/mp4", "audio/mpeg", "audio/mp3", "audio/x-m4a"}
    content_type = (file.content_type or "").split(";")[0].lower()
    if content_type not in allowed:
        raise HTTPException(415, f"Desteklenmeyen ses biçimi: {content_type or 'bilinmiyor'}")
    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(400, "Mikrofondan ses kaydı alınamadı. Tekrar dene.")
    if len(audio_bytes) > 20 * 1024 * 1024:
        raise HTTPException(413, "Ses kaydı çok uzun. Daha kısa konuşup tekrar dene.")
    try:
        client = OpenAI(api_key=api_key, base_url=GROQ_BASE_URL, timeout=60.0, max_retries=0)
        result = client.audio.transcriptions.create(
            file=(file.filename or "microphone.webm", audio_bytes),
            model="whisper-large-v3-turbo",
            language="tr",
            response_format="json",
            temperature=0.0,
        )
        transcript = (result.text or "").strip()
        if not transcript:
            raise HTTPException(422, "Ses kaydında anlaşılır konuşma bulamadım. Biraz daha yüksek sesle tekrar dene.")
        return {"text": transcript, "app_name": "Yanımda AI"}
    except HTTPException:
        raise
    except AuthenticationError:
        raise HTTPException(502, "Groq API anahtarı kabul edilmedi. Render'daki GROQ_API_KEY değerini kontrol et.")
    except RateLimitError:
        raise HTTPException(503, "Groq ses işleme kotası dolmuş olabilir. Biraz bekleyip tekrar dene.")
    except (APIConnectionError, APITimeoutError):
        raise HTTPException(503, "Groq ses tanıma servisine bağlanılamadı. İnternet bağlantısını kontrol et.")
    except APIStatusError as exc:
        logger.error("Groq transcription HTTP error: %s", exc.status_code)
        raise HTTPException(502, f"Ses tanıma servisi hata verdi (HTTP {exc.status_code}).")
    except Exception:
        logger.exception("Unexpected transcription error")
        raise HTTPException(500, "Ses kaydı işlenirken beklenmeyen hata oluştu.")
    finally:
        await file.close()

@app.post("/api/chat")
async def chat(payload: ChatRequest, request: Request):
    limit_request(request)
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return {
            "reply": "Şu anda demo modundayım. Gerçek sohbet için Render ortam değişkenlerinde GROQ_API_KEY tanımlanmalı.",
            "mode": "demo",
            "app_name": "Yanımda AI",
        }

    system_prompt = CHARACTERS[payload.character] + (
        "\n\nYANIMDA AI UYGULAMA YETENEKLERİ: "
        "Bu uygulamada mikrofonla sesli mesaj gönderme özelliği bulunur. "
        "Kullanıcı Mikrofon düğmesine basarak kaydı başlatır; 'Konuşmayı bitir' "
        "düğmesine bastığında kayıt Groq Whisper ile Türkçe metne çevrilir ve "
        "sana mesaj olarak iletilir. Sen de yanıtını üretirsin; uygulamadaki "
        "'Sesli yanıt' ayarı açıksa yanıtın tarayıcı tarafından seslendirilir. "
        "Kullanıcı bu özelliği sorarsa 'henüz aktif değil' deme; uygulamada "
        "bu kayıt-gönder-yanıt akışı kodlanmıştır. Ancak bunun kullanıcının "
        "yayındaki sitesinde çalıştığını, mikrofon izninin verildiğini veya "
        "gerçek zamanlı kesintisiz çift yönlü konuşma bulunduğunu iddia etme. "
        "Sorun yaşandığını söylerse uygulama sürümü, mikrofon izni, sunucu "
        "GROQ_API_KEY ayarı ve ses tanıma isteğinin sonucunun kontrol edilmesi "
        "gerektiğini açıkça belirt. Bu sistem telefon görüşmesi gibi sürekli "
        "canlı ses bağlantısı değil; kullanıcı kaydı bitirince ses mesajı işler."
    )
    if is_current_request(payload.message):
        try:
            current_sources = await search_context(payload.message)
            system_prompt += "\n\nGÜNCEL HABER KAYNAKLARI:\n" + current_sources + "\nYalnızca kaynakların desteklediği bilgileri aktar; kaynak ve tarihleri belirt, ayrıntı uydurma."
        except HTTPException:
            system_prompt += "\n\nHaber kaynağına erişilemedi. Güncelmiş gibi bilgi uydurma; bunu açıkça söyle."
    elif is_research_request(payload.message):
        try:
            results=await fetch_web_results(payload.message,limit=6)
            research_context="\n".join(f"- {x['title']} | {x['source']} | {x['snippet']} | {x['url']}" for x in results)
            system_prompt += "\n\nWEB ARAŞTIRMA SONUÇLARI:\n"+research_context+"\nKullanıcının araştırma isteğini bu sonuçlara dayanarak yanıtla. Kaynak bağlantılarını ver; sonuçlarda olmayan bilgiyi uydurma."
        except HTTPException:
            system_prompt += "\n\nWeb araması şu anda başarısız. Bunu kullanıcıya bildir; araştırma yapmış gibi davranma."

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(
        {"role": item.role, "content": item.content}
        for item in payload.history[-16:]
    )
    messages.append({"role": "user", "content": payload.message})

    try:
        client = OpenAI(
            api_key=api_key,
            base_url=GROQ_BASE_URL,
            timeout=45.0,
            max_retries=0,
        )
        result = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_completion_tokens=800,
        )
        answer = result.choices[0].message.content or "Bir an duraksadım. Tekrar söyler misin?"
        return {
            "reply": answer.strip(),
            "mode": "ai",
            "provider": "groq",
            "app_name": "Yanımda AI",
        }
    except AuthenticationError:
        logger.exception("Groq authentication failed")
        raise HTTPException(502, "Groq API anahtarı kabul edilmedi. Render'daki GROQ_API_KEY değerini kontrol et.")
    except RateLimitError:
        logger.exception("Groq rate limit reached")
        raise HTTPException(503, "Groq kullanım kotası veya hız sınırı aşıldı. Biraz bekleyip tekrar dene.")
    except (APIConnectionError, APITimeoutError):
        logger.exception("Groq connection failed")
        raise HTTPException(503, "Groq servisine bağlanılamadı. Daha sonra tekrar dene.")
    except APIStatusError as exc:
        logger.error("Groq HTTP error: %s", exc.status_code)
        raise HTTPException(502, f"Groq isteği başarısız oldu (HTTP {exc.status_code}). Model ayarını kontrol et.")
    except Exception:
        logger.exception("Unexpected chat error")
        raise HTTPException(500, "Beklenmeyen sunucu hatası oluştu. Render Application Logs bölümünü kontrol et.")
