const $ = (id) => document.getElementById(id);
const labels = { asya: "Asya", emir: "Emir" };
const STORAGE_KEY = "yanimda-ai-conversations-v3";
let character = "asya", mode = "3d", history = [], mediaRecorder = null, micStream = null, audioChunks = [], videoUrl = null, isSending = false;
let newsCategory = "gundem";

function readSaved() {
  try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}"); } catch { return {}; }
}
function saveHistory() {
  const saved = readSaved(); saved[character] = history.slice(-60);
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(saved)); } catch {}
}
function renderHistory() {
  const area = $("messages"); area.replaceChildren();
  if (!history.length) {
    const welcome = document.createElement("div"); welcome.className = "welcome";
    const mark = document.createElement("div"); mark.className = "welcome-mark"; mark.textContent = "✦";
    const body = document.createElement("div");
    const name = document.createElement("b"); name.textContent = labels[character];
    const greeting = document.createElement("span"); greeting.textContent = "Merhaba! Buradayım. 😊";
    const prompt = document.createElement("p"); prompt.textContent = "Bugün ne hakkında konuşmak istersin? Güncel haberleri de sorabilirsin.";
    const time = document.createElement("time"); time.textContent = "ŞİMDİ";
    body.append(name, greeting, prompt, time); welcome.append(mark, body); area.append(welcome);
  } else history.forEach((item) => addBubble(item.content, item.role, false));
  area.scrollTop = area.scrollHeight;
}
function addBubble(text, role, scroll = true) {
  const element = document.createElement("div"); element.className = `bubble ${role}`;
  if (role === "assistant") {
    const sender = document.createElement("span"); sender.className = "sender";
    sender.textContent = labels[character]; element.append(sender);
  }
  element.append(document.createTextNode(text)); $("messages").append(element);
  if (scroll) $("messages").scrollTop = $("messages").scrollHeight;
}
function setConnection(mode) {
  const status = $("connectionStatus"); if (!status) return;
  status.classList.toggle("demo", mode !== "connected");
  status.innerHTML = `<i></i>${mode === "connected" ? "Yanımda AI aktif" : mode === "demo" ? "Demo modu · Groq anahtarı gerekli" : "Bağlantı kontrol ediliyor"}`;
}
async function checkHealth() {
  try {
    const r = await fetch("/api/health", {cache:"no-store"});
    if (!r.ok) throw new Error();
    const data = await r.json();
    setConnection(data.ai_mode === "configured" ? "connected" : "demo");
  } catch { setConnection("offline"); }
}
function selectCharacter(next) {
  if (!labels[next] || next === character) return;
  character = next;
  document.querySelectorAll(".character").forEach((b) => b.classList.toggle("active", b.dataset.character === next));
  ["headerName","visualName","chatName","welcomeName"].forEach((id) => { if ($(id)) $(id).textContent = labels[next]; });
  $("chatInitial").textContent = next === "asya" ? "A" : "E";
  $("mood").textContent = next === "asya" ? "Seni dikkatle dinliyorum." : "Anlat bakalım, buradayım.";
  $("avatar3d").classList.toggle("emir", next === "emir");
  $("chatInitial").style.background = next === "asya" ? "linear-gradient(140deg,#e6b2c7,#76578f)" : "linear-gradient(140deg,#82b9cf,#435b91)";
  window.speechSynthesis?.cancel?.();
  history = readSaved()[character] || []; renderHistory();
}
document.querySelectorAll(".character").forEach((b) => b.addEventListener("click", () => selectCharacter(b.dataset.character)));

function setMode(next) {
  mode = next;
  document.querySelectorAll(".mode").forEach((b) => b.classList.toggle("active", b.dataset.mode === next));
  $("avatar3d").style.display = next === "3d" ? "block" : "none";
  $("avatarVideo").style.display = next === "video" && videoUrl ? "block" : "none";
  $("videoEmpty").classList.toggle("show", next === "video" && !videoUrl);
  $("visualNote").textContent = next === "3d" ? "Stilize 3D karakter" : "Kendi videon";
}
document.querySelectorAll(".mode").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
$("videoUpload").addEventListener("change", (event) => {
  const file = event.target.files?.[0]; if (!file) return;
  if (!/^video\/(mp4|webm)$/.test(file.type) || file.size > 100 * 1024 * 1024) {
    alert("Lütfen 100 MB'dan küçük MP4 veya WebM video seç."); event.target.value = ""; return;
  }
  if (videoUrl) URL.revokeObjectURL(videoUrl);
  videoUrl = URL.createObjectURL(file); $("avatarVideo").src = videoUrl;
  $("avatarVideo").play().catch(() => {}); setMode("video");
});

function speak(text) {
  if (!("speechSynthesis" in window)) return;
  speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "tr-TR"; utterance.rate = .98; utterance.pitch = character === "asya" ? 1.08 : .92;
  const voice = speechSynthesis.getVoices().find((v) => v.lang?.toLowerCase().startsWith("tr"));
  if (voice) utterance.voice = voice;
  utterance.onstart = () => $("voiceBars").classList.add("active");
  utterance.onend = utterance.onerror = () => $("voiceBars").classList.remove("active");
  speechSynthesis.speak(utterance);
}
function stopSpeaking() { window.speechSynthesis?.cancel?.(); $("voiceBars").classList.remove("active"); }

async function send(text) {
  text = text.trim(); if (!text || isSending) return;
  isSending = true; addBubble(text, "user"); history.push({role:"user",content:text}); saveHistory();
  $("messageInput").value = ""; $("sendBtn").disabled = true; $("typing").classList.add("show");
  try {
    const response = await fetch("/api/chat", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({message:text, character, history:history.slice(0,-1).slice(-16)})
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || `Sunucu hatası (${response.status})`);
    const answer = data.reply || "Bir an duraksadım. Tekrar söyler misin?";
    addBubble(answer, "assistant"); history.push({role:"assistant",content:answer}); saveHistory();
    if (data.mode === "ai") setConnection("connected");
    if ($("voiceReply").checked) speak(answer);
  } catch (error) {
    addBubble(error.message || "Bir sorun oluştu. Biraz sonra tekrar dene.", "assistant");
  } finally {
    isSending = false; $("typing").classList.remove("show"); $("sendBtn").disabled = false; $("messageInput").focus();
  }
}
$("sendBtn").addEventListener("click", () => send($("messageInput").value));
$("messageInput").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); send($("messageInput").value); }
});
$("messageInput").addEventListener("input", () => {
  const input = $("messageInput"); input.style.height = "auto"; input.style.height = `${Math.min(input.scrollHeight,120)}px`;
});
$("clearBtn").addEventListener("click", () => {
  if (!confirm(`${labels[character]} ile sohbet geçmişi silinsin mi?`)) return;
  history = []; saveHistory(); renderHistory(); stopSpeaking();
});
$("voiceReply").addEventListener("change", (e) => { if (!e.target.checked) stopSpeaking(); });

async function startMic() {
  const button = $("micBtn"), status = $("micStatus");
  // Tekrar basıldığında kayıt durur; kendiliğinden kapanması için zamanlayıcı yoktur.
  if (mediaRecorder && mediaRecorder.state === "recording") {
    button.textContent = "Ses işleniyor…"; button.disabled = true;
    status.textContent = "Kaydın gönderiliyor…";
    mediaRecorder.stop();
    return;
  }
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    alert("Bu tarayıcı mikrofon kaydını desteklemiyor. Güncel Chrome veya Edge ve HTTPS kullan.");
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}});
    micStream = stream; audioChunks = [];
    const mimeCandidates = ["audio/webm;codecs=opus","audio/webm","audio/ogg;codecs=opus"];
    const mimeType = mimeCandidates.find((type) => MediaRecorder.isTypeSupported(type));
    const recorder = mimeType ? new MediaRecorder(stream,{mimeType}) : new MediaRecorder(stream);
    mediaRecorder = recorder;
    recorder.ondataavailable = (event) => { if (event.data?.size) audioChunks.push(event.data); };
    recorder.onerror = (event) => {
      const detail = event.error?.message || "Tarayıcı kayıt hatası";
      cleanupMic(); button.disabled=false; button.textContent="Mikrofon"; status.textContent="Mikrofon hatası";
      alert(`Mikrofon kaydı kesildi: ${detail}`);
    };
    // Tarayıcı/işletim sistemi mikrofon izini kapatırsa sebebi gizleme.
    stream.getAudioTracks().forEach(track => {
      track.addEventListener("ended", () => {
        if (mediaRecorder === recorder && recorder.state === "recording") {
          status.textContent = "Mikrofon bağlantısı kesildi";
          button.classList.remove("listening");
        }
      });
    });
    recorder.onstop = async () => {
      const type = recorder.mimeType || mimeType || "audio/webm";
      const blob = new Blob(audioChunks,{type});
      cleanupMic();
      if (!blob.size) {
        button.disabled=false; button.textContent="Mikrofon"; status.textContent="Boş kayıt";
        alert("Ses kaydı boş geldi. Mikrofon iznini ve giriş cihazını kontrol et."); return;
      }
      status.textContent = "Ses yazıya çevriliyor…";
      try {
        const ext = type.includes("ogg") ? "ogg" : type.includes("mp4") ? "mp4" : "webm";
        const form = new FormData(); form.append("file",blob,`microphone.${ext}`);
        const response = await fetch("/api/transcribe",{method:"POST",body:form});
        const data = await response.json().catch(()=>({}));
        if (!response.ok) throw new Error(data.detail || `Ses işleme hatası (${response.status})`);
        const transcript = (data.text || "").trim();
        if (!transcript) throw new Error("Konuşman yazıya çevrilemedi. Tekrar deneyebilir misin?");
        $("messageInput").value = transcript;
        await send(transcript);
        status.textContent = "Yanıt hazır";
      } catch(error) {
        status.textContent = "Ses gönderilemedi";
        alert(error.message || "Ses karşıya gönderilemedi.");
      } finally { button.disabled=false; button.textContent="Başlat"; }
    };
    recorder.start(1000);
    button.textContent="Konuşmayı bitir"; button.classList.add("listening");
    status.textContent="Dinliyorum… Bitirmek için düğmeye bas";
  } catch(error) {
    cleanupMic(); button.disabled=false; button.textContent="Başlat";
    const reason = error?.name === "NotAllowedError" ? "Mikrofon izni reddedildi. Site ayarlarından Mikrofon → İzin ver yap." : error?.name === "NotFoundError" ? "Bilgisayarda mikrofon bulunamadı." : `Mikrofon açılamadı: ${error?.message || "bilinmeyen hata"}`;
    status.textContent="Mikrofon açılamadı"; alert(reason);
  }
}
function cleanupMic() {
  if (micStream) micStream.getTracks().forEach(track=>track.stop());
  micStream=null; mediaRecorder=null; audioChunks=[];
  const button=$("micBtn"); if(button) button.classList.remove("listening");
}
$("micBtn").addEventListener("click", startMic);
$("infoBtn").addEventListener("click", () => alert("Yanımda AI: Asya ve Emir karakterleriyle sohbet edebilir, güncel haberleri görüntüleyebilirsin."));

function safeLink(url) {
  try { const parsed = new URL(url); return ["http:","https:"].includes(parsed.protocol) ? parsed.href : "#"; }
  catch { return "#"; }
}
async function loadNews(category = newsCategory) {
  newsCategory = category;
  document.querySelectorAll(".news-tab").forEach((b) => b.classList.toggle("active", b.dataset.category === category));
  const list = $("newsList"); list.innerHTML = '<p class="news-empty">Güncel haberler alınıyor…</p>';
  try {
    const response = await fetch(`/api/news?category=${encodeURIComponent(category)}`, {cache:"no-store"});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Haberler alınamadı.");
    list.replaceChildren();
    if (!data.items?.length) { list.textContent = "Bu kategoride şu anda haber bulunamadı."; return; }
    data.items.forEach((item) => {
      const card = document.createElement("a"); card.className = "news-item";
      card.href = safeLink(item.url); card.target = "_blank"; card.rel = "noopener noreferrer";
      const source = document.createElement("small"); source.textContent = item.source || "Haber kaynağı";
      const title = document.createElement("b"); title.textContent = item.title;
      const date = document.createElement("time"); date.textContent = item.published || "";
      card.append(source, title, date); list.append(card);
    });
  } catch (error) {
    list.textContent = `${error.message} Haberler için sunucu bağlantısını kontrol et.`;
  }
}
document.querySelectorAll(".news-tab").forEach((b) => b.addEventListener("click", () => loadNews(b.dataset.category)));
$("refreshNews").addEventListener("click", () => loadNews(newsCategory));
async function runResearch() {
  const input=$("researchInput"), query=input.value.trim(); if(!query) return;
  const list=$("newsList"); list.innerHTML='<p class="news-empty">Araştırma yapılıyor…</p>';
  try {
    const response=await fetch(`/api/research?q=${encodeURIComponent(query)}`,{cache:"no-store"});
    const data=await response.json().catch(()=>({}));
    if(!response.ok) throw new Error(data.detail || "Araştırma yapılamadı.");
    list.replaceChildren();
    if(!data.items?.length){list.textContent="Bu konuda doğrulanabilir sonuç bulunamadı.";return;}
    data.items.forEach(item=>{
      const card=document.createElement("a"); card.className="news-item"; card.href=safeLink(item.url); card.target="_blank"; card.rel="noopener noreferrer";
      const source=document.createElement("small"); source.textContent=item.source || "Web sonucu";
      const title=document.createElement("b"); title.textContent=item.title;
      const snippet=document.createElement("time"); snippet.textContent=item.snippet || "Kaynağı açarak ayrıntıları incele.";
      card.append(source,title,snippet); list.append(card);
    });
  } catch(error){list.textContent=error.message;}
}
$("researchBtn").addEventListener("click",runResearch);
$("researchInput").addEventListener("keydown",e=>{if(e.key==="Enter")runResearch();});
checkHealth(); loadNews();
