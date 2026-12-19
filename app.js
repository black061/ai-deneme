const $ = (id) => document.getElementById(id);
const labels = { asya: "Asya", emir: "Emir" };
const STORAGE_KEY = "yanimda-ai-conversations-v1";
let character = "asya";
let mode = "3d";
let history = [];
let recognition = null;
let videoUrl = null;
let isSending = false;
let voicesReady = false;

function readSaved() {
  try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}"); }
  catch { return {}; }
}
function saveHistory() {
  const saved = readSaved();
  saved[character] = history.slice(-60);
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(saved)); } catch { /* storage may be disabled */ }
}
function loadHistory() {
  const saved = readSaved();
  history = Array.isArray(saved[character]) ? saved[character].slice(-60) : [];
  renderHistory();
}
function renderHistory() {
  const area = $("messages");
  area.replaceChildren();
  if (!history.length) {
    const welcome = document.createElement("div");
    welcome.className = "welcome";
    welcome.innerHTML = `<div class="welcome-mark">✦</div><div><b>${labels[character]}</b><span>Merhaba, yeniden hoş geldin! 😊</span><p>Bugün nasıl hissediyorsun? İstersen gününden bahsedebilirsin.</p><time>SOHBETE BAŞLA</time></div>`;
    area.appendChild(welcome);
  } else {
    history.forEach((item) => addBubble(item.content, item.role, false));
  }
  area.scrollTop = area.scrollHeight;
}
function setConnection(mode) {
  const status = $("connectionStatus");
  if (!status) return;
  status.classList.toggle("demo", mode === "demo");
  status.textContent = mode === "ai" ? "AI bağlantısı aktif" : mode === "demo" ? "Demo modu · API anahtarı gerekli" : "Bağlantı kontrol ediliyor";
}
async function checkHealth() {
  try {
    const response = await fetch("/api/health", { cache: "no-store" });
    if (!response.ok) throw new Error("health");
    const data = await response.json();
    setConnection(data.ai_mode === "connected" ? "ai" : "demo");
  } catch { setConnection("offline"); }
}
function selectCharacter(next) {
  if (!labels[next] || next === character) return;
  character = next;
  document.querySelectorAll(".character").forEach((button) => button.classList.toggle("active", button.dataset.character === next));
  ["headerName", "visualName", "chatName"].forEach((id) => { if ($(id)) $(id).textContent = labels[next]; });
  $("chatInitial").textContent = next === "asya" ? "A" : "E";
  $("welcomeName").textContent = labels[next];
  $("mood").textContent = next === "asya" ? "Seni dikkatle dinliyorum." : "Anlat bakalım, buradayım.";
  $("avatar3d").classList.toggle("emir", next === "emir");
  $("chatInitial").style.background = next === "asya" ? "linear-gradient(140deg,#e6b2c7,#76578f)" : "linear-gradient(140deg,#82b9cf,#435b91)";
  window.speechSynthesis?.cancel?.();
  loadHistory();
}
document.querySelectorAll(".character").forEach((button) => button.addEventListener("click", () => selectCharacter(button.dataset.character)));

function setMode(next) {
  mode = next;
  document.querySelectorAll(".mode").forEach((button) => button.classList.toggle("active", button.dataset.mode === next));
  $("avatar3d").style.display = next === "3d" ? "block" : "none";
  $("avatarVideo").style.display = next === "video" && videoUrl ? "block" : "none";
  $("videoEmpty").classList.toggle("show", next === "video" && !videoUrl);
  $("visualNote").textContent = next === "3d" ? "3D stilize avatar" : "Kendi videon";
}
document.querySelectorAll(".mode").forEach((button) => button.addEventListener("click", () => setMode(button.dataset.mode)));

$("videoUpload").addEventListener("change", (event) => {
  const file = event.target.files?.[0];
  if (!file) return;
  if (!/^video\/(mp4|webm)$/.test(file.type) || file.size > 100 * 1024 * 1024) {
    alert("Lütfen 100 MB'dan küçük bir MP4 veya WebM video seç."); event.target.value = ""; return;
  }
  if (videoUrl) URL.revokeObjectURL(videoUrl);
  videoUrl = URL.createObjectURL(file);
  $("avatarVideo").src = videoUrl;
  $("avatarVideo").style.display = "block";
  $("videoEmpty").classList.remove("show");
  $("avatarVideo").play().catch(() => {});
  setMode("video");
});

function addBubble(text, role, scroll = true) {
  const element = document.createElement("div");
  element.className = `bubble ${role}`;
  if (role === "assistant") {
    const sender = document.createElement("span");
    sender.className = "sender";
    sender.textContent = labels[character];
    element.appendChild(sender);
  }
  element.appendChild(document.createTextNode(text));
  $("messages").appendChild(element);
  if (scroll) $("messages").scrollTop = $("messages").scrollHeight;
}
function speak(text) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "tr-TR";
  utterance.rate = 0.98;
  utterance.pitch = character === "asya" ? 1.08 : 0.92;
  const voices = window.speechSynthesis.getVoices();
  const voice = voices.find((item) => item.lang?.toLowerCase().startsWith("tr"));
  if (voice) utterance.voice = voice;
  utterance.onstart = () => $("voiceBars").classList.add("active");
  utterance.onend = utterance.onerror = () => $("voiceBars").classList.remove("active");
  window.speechSynthesis.speak(utterance);
}
function stopSpeaking() {
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  $("voiceBars").classList.remove("active");
}
async function send(text) {
  text = text.trim();
  if (!text || isSending) return;
  isSending = true;
  addBubble(text, "user");
  history.push({ role: "user", content: text });
  saveHistory();
  $("messageInput").value = "";
  $("sendBtn").disabled = true;
  $("typing").classList.add("show");
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, character, history: history.slice(0, -1).slice(-16) }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "Mesaj gönderilemedi.");
    const answer = data.reply || "Bir an duraksadım. Tekrar söyler misin?";
    addBubble(answer, "assistant");
    history.push({ role: "assistant", content: answer });
    saveHistory();
    setConnection(data.mode === "ai" ? "ai" : "demo");
    if ($("voiceReply").checked) speak(answer);
  } catch (error) {
    const message = error.message?.includes("Failed to fetch")
      ? "Sunucuya bağlanamadım. Biraz sonra tekrar dene."
      : error.message || "Bir sorun oluştu. Lütfen tekrar dene.";
    addBubble(message, "assistant");
  } finally {
    isSending = false;
    $("typing").classList.remove("show");
    $("sendBtn").disabled = false;
    $("messageInput").focus();
  }
}
$("sendBtn").addEventListener("click", () => send($("messageInput").value));
$("messageInput").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); send($("messageInput").value); }
});
$("messageInput").addEventListener("input", () => {
  const input = $("messageInput"); input.style.height = "auto"; input.style.height = `${Math.min(input.scrollHeight, 120)}px`;
});
$("clearBtn").addEventListener("click", () => {
  if (!confirm(`${labels[character]} ile sohbet geçmişi silinsin mi?`)) return;
  history = []; saveHistory(); renderHistory(); stopSpeaking();
});
$("voiceReply").addEventListener("change", (event) => { if (!event.target.checked) stopSpeaking(); });
$("stopVoiceBtn")?.addEventListener("click", stopSpeaking);

function startMic() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    alert("Mikrofonla yazıya çevirme bu tarayıcıda desteklenmiyor. Güncel Chrome veya Edge kullan."); return;
  }
  if (recognition) { recognition.stop(); return; }
  const instance = new SpeechRecognition();
  recognition = instance;
  instance.lang = "tr-TR";
  instance.interimResults = true;
  instance.continuous = false;
  let finalText = "";
  $("micBtn").textContent = "Dinleniyor…";
  $("micBtn").classList.add("recording");
  instance.onresult = (event) => {
    let interim = "";
    for (let index = event.resultIndex; index < event.results.length; index++) {
      const transcript = event.results[index][0].transcript;
      if (event.results[index].isFinal) finalText += transcript + " "; else interim += transcript;
    }
    $("messageInput").value = (finalText + interim).trim();
  };
  instance.onerror = (event) => {
    if (event.error !== "no-speech" && event.error !== "aborted") console.warn("Speech recognition:", event.error);
  };
  instance.onend = () => {
    recognition = null;
    $("micBtn").textContent = "Başlat";
    $("micBtn").classList.remove("recording");
    if (finalText.trim()) send(finalText.trim());
  };
  try { instance.start(); } catch { recognition = null; $("micBtn").textContent = "Başlat"; $("micBtn").classList.remove("recording"); }
}
$("micBtn").addEventListener("click", startMic);

if ("speechSynthesis" in window) window.speechSynthesis.onvoiceschanged = () => { voicesReady = true; };
loadHistory();
checkHealth();
