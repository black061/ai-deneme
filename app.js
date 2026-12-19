const $ = (id) => document.getElementById(id);
let character = "female";
let history = [];
let recognition = null;
const names = {female:"Asya", male:"Emir"};
function setCharacter(next) {
  character = next;
  document.querySelectorAll(".person").forEach(b => b.classList.toggle("active", b.dataset.character === next));
  ["topName","stageName","welcomeName"].forEach(id => $(id).textContent = names[next]);
  $("stageMood").textContent = next === "female" ? "Buradayım, seni dinliyorum." : "Buradayım, anlat bakalım.";
  $("portrait").classList.toggle("male-portrait", next === "male");
  $("messages").innerHTML = `<div class="bubble assistant"><small>${names[next]}</small>Merhaba! 😊 Bugün nasılsın? İstersen biraz sohbet edelim.</div>`;
  history = [];
}
document.querySelectorAll(".person").forEach(b => b.addEventListener("click", () => setCharacter(b.dataset.character)));
function addBubble(text, role) {
  const div = document.createElement("div");
  div.className = `bubble ${role}`;
  if (role === "assistant") {
    const small = document.createElement("small"); small.textContent = names[character]; div.appendChild(small);
  }
  div.appendChild(document.createTextNode(text));
  $("messages").appendChild(div); $("messages").scrollTop = $("messages").scrollHeight;
}
function speak(text) {
  if (!("speechSynthesis" in window)) { $("hint").textContent = "Bu tarayıcı sesli okumayı desteklemiyor."; return; }
  speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "tr-TR"; utterance.rate = 1; utterance.pitch = character === "female" ? 1.08 : .92;
  const voices = speechSynthesis.getVoices();
  const trVoice = voices.find(v => v.lang.toLowerCase().startsWith("tr"));
  if (trVoice) utterance.voice = trVoice;
  speechSynthesis.speak(utterance);
}
async function sendMessage(text) {
  text = text.trim(); if (!text) return;
  addBubble(text, "user"); history.push({role:"user",content:text});
  $("messageInput").value = ""; $("sendBtn").disabled = true; $("hint").textContent = "Yanıt hazırlanıyor...";
  try {
    const response = await fetch("/api/chat", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:text,character,history:history.slice(0,-1)})});
    if (!response.ok) throw new Error("Sunucu yanıt vermedi");
    const data = await response.json(); const reply = data.reply || "Şu an cevap veremedim.";
    addBubble(reply,"assistant"); history.push({role:"assistant",content:reply});
    if ($("voiceReply").checked) speak(reply);
    $("hint").textContent = "Enter ile gönder · Shift + Enter ile yeni satır";
  } catch(e) {
    addBubble("Bağlantı kurulamadı. Sunucunun çalıştığını kontrol edip tekrar dener misin?","assistant");
    $("hint").textContent = "Sunucu bağlantısı kurulamadı.";
  } finally { $("sendBtn").disabled = false; }
}
$("sendBtn").addEventListener("click",()=>sendMessage($("messageInput").value));
$("messageInput").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();sendMessage($("messageInput").value)}});
$("clearBtn").addEventListener("click",()=>{history=[];$("messages").innerHTML="";addBubble("Sohbeti temizledik. Nereden başlamak istersin?","assistant")});
$("micBtn").addEventListener("click",()=>{
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) { $("hint").textContent="Ses tanıma bu tarayıcıda desteklenmiyor. Chrome kullanabilirsin."; return; }
  if (recognition) { recognition.stop(); return; }
  recognition = new SpeechRecognition(); recognition.lang="tr-TR"; recognition.interimResults=true; recognition.continuous=false;
  $("micBtn").classList.add("listening"); $("hint").textContent="Seni dinliyorum...";
  recognition.onresult = e => { let transcript=""; for(let i=e.resultIndex;i<e.results.length;i++) transcript+=e.results[i][0].transcript; $("messageInput").value=transcript; };
  recognition.onerror = () => {$("hint").textContent="Mikrofon kullanılamadı. Tarayıcı izinlerini kontrol et.";};
  recognition.onend = () => {$("micBtn").classList.remove("listening");recognition=null;if($("messageInput").value.trim())sendMessage($("messageInput").value);};
  recognition.start();
});
