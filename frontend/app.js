const API = "";

const STORAGE_CHAT = "habitflow_chat_v1";
const STORAGE_USER = "habitflow_user_id_v1";

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const AGENT_LABELS = {
  collector: "Collector",
  analyzer: "Analyzer",
  coach: "Coach",
  guardian: "Guardian",
  notifier: "Notifier",
};

const WELCOME =
  "Olá! Sou o **HabitFlow Coach**. Conte como foi seu dia ou peça uma análise dos seus hábitos.";

let chatHistory = [];

// --- Persistence ---

function loadUserId() {
  const saved = localStorage.getItem(STORAGE_USER);
  if (saved) $("#user-id").value = saved;
}

function saveUserId() {
  localStorage.setItem(STORAGE_USER, getUserId());
}

function loadChatHistory() {
  try {
    const raw = localStorage.getItem(STORAGE_CHAT);
    chatHistory = raw ? JSON.parse(raw) : [];
  } catch {
    chatHistory = [];
  }
}

function saveChatHistory() {
  localStorage.setItem(STORAGE_CHAT, JSON.stringify(chatHistory));
}

function clearChatHistory() {
  chatHistory = [];
  localStorage.removeItem(STORAGE_CHAT);
  $("#chat-messages").innerHTML = "";
  pushMessage("agent", WELCOME, []);
}

// --- Init ---

function initChat() {
  loadUserId();
  loadChatHistory();

  if (chatHistory.length === 0) {
    pushMessage("agent", WELCOME, []);
  } else {
    chatHistory.forEach((msg) => renderMessage(msg));
  }

  $("#chat-message").focus();
}

function getUserId() {
  return $("#user-id").value.trim();
}

// --- Messages ---

function pushMessage(role, text, agents = [], meta = null) {
  const entry = { role, text, agents, meta };
  chatHistory.push(entry);
  saveChatHistory();
  renderMessage(entry);
}

function renderMessage({ role, text, agents = [], meta = null }) {
  const el = document.createElement("div");
  el.className = `msg msg--${role}`;

  if (role === "agent") {
    const pipeline =
      agents.length > 0
        ? `<div class="msg__pipeline">${agents
            .map((a) => `<span class="agent-tag">${AGENT_LABELS[a] || a}</span>`)
            .join('<span class="agent-arrow">→</span>')}</div>`
        : "";

    el.innerHTML = `
      <div class="msg__avatar">🌿</div>
      <div class="msg__body">
        ${pipeline}
        <div class="msg__text">${formatText(text)}</div>
        ${meta ? `<div class="msg__meta">${escapeHtml(meta)}</div>` : ""}
      </div>`;
  } else {
    el.innerHTML = `
      <div class="msg__body msg__body--user">
        <div class="msg__text">${escapeHtml(text)}</div>
      </div>`;
  }

  const container = $("#chat-messages");
  container.appendChild(el);
  container.scrollTop = container.scrollHeight;
}

function formatText(text) {
  return escapeHtml(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    .replace(/\n/g, "<br>");
}

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showTyping(show) {
  $("#chat-typing").classList.toggle("hidden", !show);
  if (show) {
    const c = $("#chat-messages");
    c.scrollTop = c.scrollHeight;
  }
}

// --- API ---

async function api(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data.detail?.message || data.detail || res.statusText;
    throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return data;
}

async function sendMessage(text) {
  const trimmed = text.trim();
  if (!trimmed) return;

  saveUserId();
  pushMessage("user", trimmed);
  $("#chat-message").value = "";
  setInputEnabled(false);
  showTyping(true);

  try {
    const data = await api("/agents/chat", {
      method: "POST",
      body: JSON.stringify({
        user_id: getUserId(),
        message: trimmed,
        consent: true,
      }),
    });

    showTyping(false);
    const meta =
      data.processing_time_ms != null
        ? `${data.intent} · ${data.processing_time_ms}ms`
        : null;
    pushMessage("agent", data.reply, data.agents || [], meta);
  } catch (err) {
    showTyping(false);
    pushMessage("agent", `Desculpe, ocorreu um erro: ${err.message}`, []);
  } finally {
    setInputEnabled(true);
    $("#chat-message").focus();
  }
}

function setInputEnabled(enabled) {
  $("#chat-message").disabled = !enabled;
  $("#btn-send").disabled = !enabled;
  $$(".chip").forEach((c) => (c.disabled = !enabled));
}

// --- Events ---

$("#form-chat").addEventListener("submit", (e) => {
  e.preventDefault();
  sendMessage($("#chat-message").value);
});

$$(".chip").forEach((chip) => {
  chip.addEventListener("click", () => sendMessage(chip.dataset.msg));
});

$("#btn-settings").addEventListener("click", () => {
  $("#settings").classList.toggle("hidden");
});

$("#btn-seed").addEventListener("click", () => {
  sendMessage("Carregar demo");
});

$("#user-id").addEventListener("change", saveUserId);
$("#user-id").addEventListener("blur", saveUserId);

$("#btn-clear-chat")?.addEventListener("click", () => {
  if (confirm("Limpar histórico da conversa?")) clearChatHistory();
});

async function checkHealth() {
  const el = $("#health-status");
  try {
    await api("/health");
    el.innerHTML = `<span class="dot dot--ok"></span>`;
  } catch {
    el.innerHTML = `<span class="dot dot--err"></span>`;
  }
}

initChat();
checkHealth();
