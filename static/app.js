const $ = id => document.getElementById(id);
let character = "asya", mode = "3d", history = [], recognition = null, videoUrl = null;
const labels = {asya:"Asya", emir:"Emir"};
function selectCharacter(id) {
  character = id;
  document.querySelectorAll(".character").forEach(b => b.classList.toggle("active", b.dataset.character === id));
  $("headerName").textContent = $("visualName").textContent = $("chatName").textContent = $("welcomeName").textContent = labels[id];
  $("chatInitial").textContent = id === "asya" ? "A" : "E";
  $("mood").textContent = id === "asya" ? "Seni dinliyorum." : "Anlat bakalım, buradayım.";
  $("avatar3d").classList.toggle("emir", id === "emir");
  $("chatInitial").style.background = id === "asya" ? "linear-gradient(140deg,#dca6c0,#76578f)" : "linear-gradient(140deg,#82b9cf,#435b91)";
  history = [];
  $("messages").innerHTML = `<div class="welcome"><div class="welcome-mark">✦</div><div><b>${labels[id]}</b><span>Yeniden merhaba! 😊</span><p>Bugün neler konuşalım?</p><time>ŞİMDİ</time></div></div>`;
}
document.querySelectorAll(".character").forEach(b => b.addEventListener("click", () => selectCharacter(b.dataset.character)));
function setMode(next) {
  mode = next;
  document.querySelectorAll(".mode").forEach(b => b.classList.toggle("active", b.dataset.mode === next));
  $("avatar3d").style.display = next === "3d" ? "block" : "none";
  $("avatarVideo").style.display = next === "video" && videoUrl ? "block" : "none";
  $("videoEmpty").classList.toggle("show", next === "video" && !videoUrl);
}
document.querySelectorAll(".mode").forEach(b => b.addEventListener("click", () => setMode(b.dataset.mode)));
$("videoUpload").addEventListener("change", e => {
  const file = e.target.files[0]; if (!file) return;
  if (videoUrl) URL.revokeObjectURL(videoUrl);
  videoUrl = URL.createObjectURL(file); $("avatarVideo").src = videoUrl; $("avatarVideo").style.display = "block";
  $("videoEmpty").classList.remove("show"); $("avatarVideo").play().catch(()=>{});
});
function bubble(text, role) {
  const el = document.createElement("div"); el.className = `bubble ${role}`;
  if (role === "assistant") { const s = document.createElement("span"); s.className = "sender"; s.textContent = labels[character]; el.appendChild(s); }
  el.appendChild(document.createTextNode(text)); $("messages").appendChild(el); $("messages").scrollTop = $("messages").scrollHeight;
}
function speak(text) {
  if (!("speechSynthesis" in window)) return;
  speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(text); u.lang = "tr-TR";
  u.rate = 1; u.pitch = character === "asya" ? 1.06 : .92;
  const v = speechSynthesis.getVoices().find(v => v.lang.toLowerCase().startsWith("tr")); if (v) u.voice = v;
  u.onstart = () => $("voiceBars").classList.add("active"); u.onend = () => $("voiceBars").classList.remove("active");
  speechSynthesis.speak(u);
}
async function send(text) {
  text = text.trim(); if (!text) return;
  bubble(text, "user"); history.push({role:"user",content:text}); $("messageInput").value = "";
  $("sendBtn").disabled = true; $("typing").classList.add("show");
  try {
    const r = await fetch("/api/chat", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:text,character,history:history.slice(0,-1)})});
    if (!r.ok) throw new Error("HTTP "+r.status);
    const data = await r.json(); const answer = data.reply || "Bir an duraksadım, tekrar söyler misin?";
    bubble(answer,"assistant"); history.push({role:"assistant",content:answer});
    if ($("voiceReply").checked) speak(answer);
  } catch(e) { bubble("Sunucuya bağlanamadım. Uygulamanın çalıştığını kontrol edip yeniden dener misin?","assistant"); }
  finally { $("typing").classList.remove("show"); $("sendBtn").disabled = false; $("messageInput").focus(); }
}
$("sendBtn").addEventListener("click", () => send($("messageInput").value));
$("messageInput").addEventListener("keydown", e => { if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send($("messageInput").value);} });
$("clearBtn").addEventListener("click", () => {history=[];$("messages").innerHTML="";bubble("Sohbeti sıfırladık. Nereden başlayalım?","assistant");});
function startMic() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { alert("Mikrofonla yazıya çevirme bu tarayıcıda desteklenmiyor. Güncel Chrome veya Edge deneyebilirsin."); return; }
  if (recognition) { recognition.stop(); return; }
  recognition = new SR(); recognition.lang="tr-TR"; recognition.interimResults=true; recognition.continuous=false;
  $("micBtn").textContent="Dinliyor…"; $("micBtn").style.background="#5a3c56";
  recognition.onresult = e => {let t="";for(let i=e.resultIndex;i<e.results.length;i++)t+=e.results[i][0].transcript;$("messageInput").value=t;};
  recognition.onerror = () => {};
  recognition.onend = () => {recognition=null;$("micBtn").textContent="Başlat";$("micBtn").style.background="";if($("messageInput").value.trim())send($("messageInput").value);};
  recognition.start();
}
$("micBtn").addEventListener("click", startMic);
