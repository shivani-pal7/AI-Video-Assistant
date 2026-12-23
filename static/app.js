const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);

const state = {
  mode: "url",
  language: "english",
  file: null,
  jobId: null,
  steps: [],
  result: null,
  tab: "summary",
  questions: 0,
  polling: null,
};

/* ---------- Helpers ---------- */
function toast(msg, isError = false) {
  const t = $("#toast");
  t.textContent = msg;
  t.className = "toast show" + (isError ? " error" : "");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.className = "toast"), 3200);
}

function md(text) {
  const html = marked.parse(text || "_Kuch nahi mila._", { breaks: true });
  return DOMPurify.sanitize(html);
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function show(id) {
  ["#home", "#loading", "#results"].forEach((s) => $(s).classList.add("hidden"));
  $(id).classList.remove("hidden");
  $("#newBtn").classList.toggle("hidden", id === "#home");
}

/* ---------- Theme ---------- */
(function initTheme() {
  const saved = localStorage.getItem("theme") || "dark";
  document.documentElement.dataset.theme = saved;
  $("#themeBtn").textContent = saved === "dark" ? "🌙" : "☀️";
})();

$("#themeBtn").addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("theme", next);
  $("#themeBtn").textContent = next === "dark" ? "🌙" : "☀️";
});

/* ---------- Input controls ---------- */
$$("#modeSeg .seg-btn").forEach((b) =>
  b.addEventListener("click", () => {
    $$("#modeSeg .seg-btn").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    state.mode = b.dataset.mode;
    $("#urlPane").classList.toggle("hidden", state.mode !== "url");
    $("#filePane").classList.toggle("hidden", state.mode !== "file");
  })
);

$$("#langSeg .seg-btn").forEach((b) =>
  b.addEventListener("click", () => {
    $$("#langSeg .seg-btn").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    state.language = b.dataset.lang;
  })
);

const dz = $("#dropzone");
const fileInput = $("#fileInput");

function setFile(f) {
  if (!f) return;
  state.file = f;
  $("#dzTitle").textContent = `✅ ${f.name} (${(f.size / 1024 / 1024).toFixed(1)} MB)`;
}
fileInput.addEventListener("change", () => setFile(fileInput.files[0]));
["dragenter", "dragover"].forEach((e) =>
  dz.addEventListener(e, (ev) => { ev.preventDefault(); dz.classList.add("drag"); })
);
["dragleave", "drop"].forEach((e) =>
  dz.addEventListener(e, (ev) => { ev.preventDefault(); dz.classList.remove("drag"); })
);
dz.addEventListener("drop", (ev) => setFile(ev.dataTransfer.files[0]));

$("#urlInput").addEventListener("keydown", (e) => { if (e.key === "Enter") analyze(); });
$("#analyzeBtn").addEventListener("click", analyze);
$("#newBtn").addEventListener("click", reset);

/* ---------- Analyze ---------- */
async function analyze() {
  const url = $("#urlInput").value.trim();
  if (state.mode === "url" && !url) return toast("Pehle YouTube URL daalo.", true);
  if (state.mode === "file" && !state.file) return toast("Pehle koi file chuno.", true);

  const fd = new FormData();
  fd.append("language", state.language);
  if (state.mode === "url") fd.append("source", url);
  else fd.append("file", state.file);

  const btn = $("#analyzeBtn");
  btn.disabled = true;
  btn.textContent = "Uploading...";

  try {
    const res = await fetch("/api/process", { method: "POST", body: fd });
    if (!res.ok) throw new Error((await res.json()).detail || "Server error");
    const data = await res.json();
    state.jobId = data.job_id;
    state.steps = data.steps;
    renderSteps(0);
    show("#loading");
    startPolling();
  } catch (err) {
    toast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "✨ Analyze karo";
  }
}

function renderSteps(current) {
  $("#stepList").innerHTML = state.steps
    .map((s, i) => {
      const cls = i < current ? "done" : i === current ? "active" : "";
      return `<li class="${cls}"><span class="dot">${i < current ? "✓" : ""}</span>${s}</li>`;
    })
    .join("");
  $("#progressBar").style.width = `${Math.round((current / state.steps.length) * 100)}%`;
}

function startPolling() {
  clearInterval(state.polling);
  state.polling = setInterval(async () => {
    try {
      const res = await fetch(`/api/status/${state.jobId}`);
      const job = await res.json();
      if (job.status === "running") renderSteps(job.step);
      else if (job.status === "done") {
        clearInterval(state.polling);
        renderSteps(state.steps.length);
        setTimeout(() => showResults(job.result), 500);
      } else if (job.status === "error") {
        clearInterval(state.polling);
        toast("❌ " + job.error, true);
        show("#home");
      }
    } catch (e) {
      clearInterval(state.polling);
      toast("Server se connection toot gaya.", true);
      show("#home");
    }
  }, 1000);
}

/* ---------- Results ---------- */
function showResults(r) {
  state.result = r;
  state.questions = 0;
  $("#resTitle").textContent = r.title || "Untitled video";
  const words = r.transcript.split(/\s+/).filter(Boolean).length;
  $("#stWords").textContent = words.toLocaleString();
  $("#stRead").textContent = `~${Math.max(1, Math.round(words / 200))} min`;
  $("#stLang").textContent = r.language === "hinglish" ? "Hinglish" : "English";
  $("#stQs").textContent = "0";
  $("#downloadBtn").href = `/api/report/${state.jobId}`;
  $("#chatBox").innerHTML = `<div class="msg bot"><div class="avatar">🤖</div><div class="bubble">Hi! Is video ke baare me kuch bhi poochho 👇</div></div>`;
  $("#suggest").classList.remove("hidden");
  selectTab("summary");
  show("#results");
}

$$("#tabs .tab").forEach((t) => t.addEventListener("click", () => selectTab(t.dataset.tab)));

function selectTab(name) {
  state.tab = name;
  $$("#tabs .tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  $("#panel-text").classList.toggle("hidden", ["transcript", "chat"].includes(name));
  $("#panel-transcript").classList.toggle("hidden", name !== "transcript");
  $("#panel-chat").classList.toggle("hidden", name !== "chat");

  if (name === "transcript") renderTranscript("");
  else if (name !== "chat") $("#textContent").innerHTML = md(state.result[name]);
  else $("#chatInput").focus();
}

$("#copyBtn").addEventListener("click", async () => {
  await navigator.clipboard.writeText(state.result[state.tab] || "");
  toast("Copy ho gaya ✅");
});

/* Transcript search */
function renderTranscript(q) {
  const text = state.result.transcript;
  const box = $("#trContent");
  if (!q) {
    box.textContent = text;
    $("#trCount").textContent = "";
    return;
  }
  const re = new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi");
  const count = (text.match(re) || []).length;
  $("#trCount").textContent = `${count} match mile`;
  box.innerHTML = escapeHtml(text).replace(
    new RegExp(escapeHtml(q).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"),
    (m) => `<mark>${m}</mark>`
  );
  const first = box.querySelector("mark");
  if (first) first.scrollIntoView({ block: "center", behavior: "smooth" });
}
$("#trSearch").addEventListener("input", (e) => renderTranscript(e.target.value.trim()));

/* ---------- Chat ---------- */
function addMsg(role, html, isHtml = false) {
  const div = document.createElement("div");
  div.className = `msg ${role === "user" ? "user" : "bot"}`;
  div.innerHTML = `<div class="avatar">${role === "user" ? "🧑‍💻" : "🤖"}</div><div class="bubble"></div>`;
  const bubble = div.querySelector(".bubble");
  if (isHtml) bubble.innerHTML = html;
  else bubble.textContent = html;
  $("#chatBox").appendChild(div);
  $("#chatBox").scrollTop = $("#chatBox").scrollHeight;
  return bubble;
}

async function sendQuestion(q) {
  if (!q) return;
  $("#suggest").classList.add("hidden");
  addMsg("user", q);
  const bubble = addMsg("bot", `<div class="typing"><i></i><i></i><i></i></div>`, true);
  $("#chatInput").disabled = true;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_id: state.jobId, question: q }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Error");
    bubble.innerHTML = md(data.answer);
    state.questions++;
    $("#stQs").textContent = state.questions;
  } catch (err) {
    bubble.textContent = "❌ " + err.message;
  } finally {
    $("#chatInput").disabled = false;
    $("#chatInput").focus();
    $("#chatBox").scrollTop = $("#chatBox").scrollHeight;
  }
}

$("#chatForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const q = $("#chatInput").value.trim();
  $("#chatInput").value = "";
  sendQuestion(q);
});
$$("#suggest button").forEach((b) => b.addEventListener("click", () => sendQuestion(b.textContent)));

/* ---------- Reset ---------- */
function reset() {
  clearInterval(state.polling);
  state.jobId = null;
  state.result = null;
  state.file = null;
  fileInput.value = "";
  $("#urlInput").value = "";
  $("#dzTitle").textContent = "File yahan drag karo ya click karo";
  show("#home");
}
