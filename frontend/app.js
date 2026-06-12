"use strict";

const MAX_BYTES = 20 * 1024 * 1024;
const STORAGE_KEY = "pdfchat.ui.v1";

const $ = (sel) => document.querySelector(sel);

const els = {
  dropzone: $("#dropzone"),
  fileInput: $("#fileInput"),
  docList: $("#docList"),
  docsCount: $("#docsCount"),
  docsEmpty: $("#docsEmpty"),
  conversationList: $("#conversationList"),
  conversationCount: $("#conversationCount"),
  messages: $("#messages"),
  welcome: $("#welcome"),
  input: $("#input"),
  sendBtn: $("#sendBtn"),
  newChatBtn: $("#newChatBtn"),
  toasts: $("#toasts"),
  sidebar: $("#sidebar"),
  menuToggle: $("#menuToggle"),
  suggestions: $("#suggestions"),
  chatContext: $("#chatContext"),
  modalOverlay: $("#modalOverlay"),
  modalIcon: $("#modalIcon"),
  modalTitle: $("#modalTitle"),
  modalMessage: $("#modalMessage"),
  modalInput: $("#modalInput"),
  modalCancel: $("#modalCancel"),
  modalConfirm: $("#modalConfirm"),
};

const ICONS = {
  edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z"/></svg>',
  trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2m2 0v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M10 11v6M14 11v6"/></svg>',
};

const state = {
  activeConversationId: null,
  conversations: [],
  busy: false,
};

/* ----------------------------- helpers ----------------------------- */

function toast(message, kind = "") {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.textContent = message;
  els.toasts.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity .3s";
    setTimeout(() => el.remove(), 300);
  }, 3600);
}

/* ----------------------------- modal ----------------------------- */

let modalResolver = null;

function closeModal(result) {
  els.modalOverlay.classList.remove("open");
  els.modalOverlay.setAttribute("aria-hidden", "true");
  const resolve = modalResolver;
  modalResolver = null;
  if (resolve) resolve(result);
}

/**
 * Open a modal dialog. Returns a Promise that resolves to:
 *  - the trimmed input value (prompt mode) or true (confirm mode) on confirm,
 *  - null if cancelled/dismissed.
 */
function openModal({ title, message = "", icon = "edit", danger = false, confirmText = "Confirm", prompt = false, defaultValue = "" }) {
  // Resolve any modal already open so we never leak a pending promise.
  if (modalResolver) closeModal(null);

  els.modalIcon.className = `modal-icon ${danger ? "danger" : ""}`;
  els.modalIcon.innerHTML = ICONS[icon] || ICONS.edit;
  els.modalTitle.textContent = title;
  els.modalMessage.innerHTML = message;
  els.modalMessage.style.display = message ? "block" : "none";

  els.modalConfirm.textContent = confirmText;
  els.modalConfirm.classList.toggle("danger", danger);

  if (prompt) {
    els.modalInput.hidden = false;
    els.modalInput.value = defaultValue;
  } else {
    els.modalInput.hidden = true;
    els.modalInput.value = "";
  }

  els.modalOverlay.classList.add("open");
  els.modalOverlay.setAttribute("aria-hidden", "false");

  if (prompt) {
    setTimeout(() => {
      els.modalInput.focus();
      els.modalInput.select();
    }, 60);
  } else {
    setTimeout(() => els.modalConfirm.focus(), 60);
  }

  return new Promise((resolve) => {
    modalResolver = resolve;
  });
}

function confirmModalResult() {
  if (!els.modalInput.hidden) {
    const value = els.modalInput.value.trim();
    if (!value) {
      els.modalInput.focus();
      return; // keep the modal open until a non-empty value is given
    }
    closeModal(value);
  } else {
    closeModal(true);
  }
}

els.modalConfirm.addEventListener("click", confirmModalResult);
els.modalCancel.addEventListener("click", () => closeModal(null));
els.modalOverlay.addEventListener("click", (e) => {
  if (e.target === els.modalOverlay) closeModal(null);
});
els.modalInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    confirmModalResult();
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && els.modalOverlay.classList.contains("open")) {
    closeModal(null);
  }
});

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function hideWelcome() {
  if (els.welcome) {
    els.welcome.remove();
    els.welcome = null;
  }
}

function scrollToBottom() {
  els.messages.scrollTop = els.messages.scrollHeight;
}

function nowIso() {
  return new Date().toISOString();
}

function newId() {
  return crypto.randomUUID ? crypto.randomUUID() : String(Date.now() + Math.random());
}

function activeConversation() {
  return state.conversations.find((c) => c.id === state.activeConversationId) || null;
}

function saveState() {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        activeConversationId: state.activeConversationId,
        conversations: state.conversations,
      })
    );
  } catch (err) {
    // Most likely the storage quota was exceeded (very long histories).
    console.error("Failed to persist state:", err);
    toast("Couldn't save chats locally (storage full).", "err");
  }
}

function loadState() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    state.conversations = Array.isArray(saved.conversations) ? saved.conversations : [];
    // Backfill documents array for conversations saved before per-chat scoping.
    state.conversations.forEach((c) => {
      if (!Array.isArray(c.documents)) c.documents = [];
    });
    state.activeConversationId = saved.activeConversationId || state.conversations[0]?.id || null;
  } catch (_) {
    state.conversations = [];
    state.activeConversationId = null;
  }
}

function createConversation(title = "New conversation") {
  const conversation = {
    id: newId(),
    sessionId: null,
    title,
    createdAt: nowIso(),
    updatedAt: nowIso(),
    messages: [],
    documents: [],
  };
  state.conversations.unshift(conversation);
  state.activeConversationId = conversation.id;
  saveState();
  renderConversations();
  renderMessages();
  renderDocuments();
  return conversation;
}

function ensureConversation() {
  return activeConversation() || createConversation();
}

function formatRelativeTime(iso) {
  const diff = Date.now() - new Date(iso).getTime();
  const minutes = Math.max(1, Math.round(diff / 60000));
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.round(hours / 24);
  return `${days}d ago`;
}

function renderConversations() {
  els.conversationList.innerHTML = "";
  els.conversationCount.textContent = String(state.conversations.length);

  state.conversations.forEach((conversation) => {
    const li = document.createElement("li");
    li.className = `conversation-item ${conversation.id === state.activeConversationId ? "active" : ""}`;
    li.dataset.id = conversation.id;
    const messageCount = conversation.messages.length;
    const docs = conversation.documents || [];
    let docLabel;
    if (!docs.length) {
      docLabel = "No documents";
    } else if (docs.length === 1) {
      docLabel = docDisplayName(docs[0]);
    } else {
      docLabel = `${docs.length} documents`;
    }
    li.innerHTML = `
      <button class="conversation-main" data-action="select" title="${escapeHtml(conversation.title)}">
        <span class="conversation-title">${escapeHtml(conversation.title)}</span>
        <span class="conversation-doc">${docs.length ? "&#128196; " : ""}${escapeHtml(docLabel)}</span>
        <span class="conversation-sub">${messageCount} message${messageCount === 1 ? "" : "s"} · ${escapeHtml(formatRelativeTime(conversation.updatedAt))}</span>
      </button>
      <span class="conversation-actions">
        <button class="conversation-action" data-action="rename" title="Rename" aria-label="Rename conversation">✎</button>
        <button class="conversation-action" data-action="delete" title="Delete" aria-label="Delete conversation">×</button>
      </span>`;
    els.conversationList.appendChild(li);
  });
}

function docDisplayName(doc) {
  return doc.original_name || doc.file_name || "document";
}

function renderDocuments() {
  const conversation = activeConversation();
  const documents = conversation ? conversation.documents : [];
  els.docList.innerHTML = "";
  documents.forEach(addDocToList);
  els.docsCount.textContent = String(documents.length);
  if (els.docsEmpty) {
    els.docsEmpty.style.display = documents.length ? "none" : "block";
    els.docsEmpty.textContent = "No documents in this chat yet. Upload a PDF to start chatting.";
  }
  renderChatContext();
}

function renderChatContext() {
  if (!els.chatContext) return;
  const conversation = activeConversation();
  const documents = conversation ? conversation.documents : [];

  if (!documents.length) {
    els.chatContext.classList.add("empty");
    els.chatContext.textContent = "No documents in this chat — upload a PDF";
    return;
  }

  els.chatContext.classList.remove("empty");
  const first = docDisplayName(documents[0]);
  const extra = documents.length > 1 ? ` + ${documents.length - 1} more` : "";
  const pdfIcon =
    '<svg viewBox="0 0 24 24" width="14" height="14"><path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M14 2v6h6" fill="none" stroke="currentColor" stroke-width="1.7"/></svg>';
  els.chatContext.innerHTML = `<span class="doc-pill">${pdfIcon}<span>Chatting with: ${escapeHtml(first)}${escapeHtml(extra)}</span></span>`;
}

/* ----------------------------- messages ----------------------------- */

function welcomeMarkup(title = "Chat with your PDFs", text = "Upload a document, then ask questions. Answers are grounded in your files and cite the exact page.") {
  return `
    <div class="welcome-orb"></div>
    <h2>${escapeHtml(title)}</h2>
    <p>${escapeHtml(text)}</p>
    <div class="suggestions" id="suggestions">
      <button class="chip">What is this document about?</button>
      <button class="chip">Summarize the key points</button>
      <button class="chip">List the main takeaways</button>
    </div>`;
}

function renderWelcome(title, text) {
  els.messages.innerHTML = "";
  const w = document.createElement("div");
  w.className = "welcome";
  w.innerHTML = welcomeMarkup(title, text);
  els.messages.appendChild(w);
  els.welcome = w;
}

function addMessage(role, text = "", { save = false, sources = [] } = {}) {
  hideWelcome();
  const row = document.createElement("div");
  row.className = `msg ${role}`;

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "You" : "AI";

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;

  row.appendChild(avatar);
  row.appendChild(bubble);
  els.messages.appendChild(row);
  if (sources.length) renderSources(bubble, sources);
  if (save) persistMessage(role, text, sources);
  scrollToBottom();
  return { row, bubble };
}

function persistMessage(role, text, sources = []) {
  const conversation = ensureConversation();
  conversation.messages.push({ role, text, sources, createdAt: nowIso() });
  conversation.updatedAt = nowIso();
  if (role === "user" && conversation.title === "New conversation") {
    conversation.title = text.trim().slice(0, 42) || "New conversation";
  }
  saveState();
  renderConversations();
}

function renderMessages() {
  const conversation = activeConversation();
  if (!conversation || !conversation.messages.length) {
    renderWelcome(
      conversation ? conversation.title : "Chat with your PDFs",
      conversation ? "Ask a question to start this conversation." : "Upload a document, then ask questions. Answers are grounded in your files and cite the exact page."
    );
    return;
  }

  els.messages.innerHTML = "";
  els.welcome = null;
  conversation.messages.forEach((msg) => {
    addMessage(msg.role, msg.text, { sources: msg.sources || [] });
  });
  scrollToBottom();
}

function addTypingIndicator() {
  const { row, bubble } = addMessage("bot", "");
  bubble.innerHTML = '<span class="typing"><span></span><span></span><span></span></span>';
  return { row, bubble };
}

function renderSources(bubble, sources) {
  if (!sources || !sources.length) return;
  const wrap = document.createElement("div");
  wrap.className = "sources";
  wrap.innerHTML = `<div class="sources-label">${sources.length} source${sources.length > 1 ? "s" : ""}</div>`;

  sources.forEach((s) => {
    const file = s.file_name || s.source || "document";
    const page = s.page === null || s.page === undefined ? "" : `p. ${s.page + 1}`;
    const det = document.createElement("details");
    det.className = "cite";
    det.innerHTML = `
      <summary>
        <span class="badge">PDF</span>
        <span class="cite-file">${escapeHtml(file)}</span>
        <span class="cite-page">${escapeHtml(page)}</span>
      </summary>
      <div class="snippet">${escapeHtml(s.snippet || "")}</div>`;
    wrap.appendChild(det);
  });
  bubble.parentElement.appendChild(wrap);
  scrollToBottom();
}

/* ----------------------------- chat (SSE stream) ----------------------------- */

async function sendQuestion(question) {
  if (!question.trim() || state.busy) return;
  const conversation = ensureConversation();
  state.busy = true;
  els.sendBtn.disabled = true;

  addMessage("user", question, { save: true });
  els.input.value = "";
  autoGrow();

  const typing = addTypingIndicator();
  let answerStarted = false;
  let bubble = typing.bubble;
  let answerText = "";
  let pendingSources = [];
  let doneSeen = false;

  try {
    const res = await fetch("/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        session_id: conversation.sessionId,
        conversation_id: conversation.id,
      }),
    });

    if (!res.ok || !res.body) {
      let detail = "Request failed.";
      try { detail = (await res.json()).detail || detail; } catch (_) {}
      throw new Error(detail);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const events = buffer.split("\n\n");
      buffer = events.pop(); // keep incomplete trailing chunk

      for (const block of events) {
        const evMatch = block.match(/event:\s*(.*)/);
        const dataMatch = block.match(/data:\s*([\s\S]*)/);
        if (!evMatch || !dataMatch) continue;
        const event = evMatch[1].trim();
        let data = {};
        try { data = JSON.parse(dataMatch[1]); } catch (_) { continue; }

        if (event === "metadata") {
          if (data.session_id) {
            conversation.sessionId = data.session_id;
            saveState();
          }
          pendingSources = data.sources || [];
        } else if (event === "token") {
          if (!answerStarted) {
            bubble.textContent = "";
            bubble.classList.add("caret");
            answerStarted = true;
          }
          answerText += data.text || "";
          bubble.textContent = answerText;
          scrollToBottom();
        } else if (event === "error") {
          throw new Error("The model failed to generate an answer.");
        } else if (event === "done") {
          doneSeen = true;
          bubble.classList.remove("caret");
          renderSources(bubble, pendingSources);
          persistMessage("bot", answerText || "(no response)", pendingSources);
        }
      }
    }
    bubble.classList.remove("caret");
    if (!answerStarted) bubble.textContent = "(no response)";
    if (answerStarted && !doneSeen) {
      renderSources(bubble, pendingSources);
      persistMessage("bot", answerText, pendingSources);
    }
  } catch (err) {
    const offline = err instanceof TypeError; // fetch network failure
    const msg = offline ? "Can't reach the server. Check that it's running." : (err.message || "Something went wrong.");
    bubble.classList.remove("caret");
    bubble.classList.add("error");
    bubble.textContent = `⚠ ${msg}`;
    persistMessage("bot", bubble.textContent, []);
    toast(msg, "err");
  } finally {
    state.busy = false;
    els.sendBtn.disabled = false;
    els.input.focus();
  }
}

/* ----------------------------- upload ----------------------------- */

function addDocToList(file) {
  const li = document.createElement("li");
  li.className = "doc-item";
  li.innerHTML = `
    <svg class="doc-ico" viewBox="0 0 24 24" width="18" height="18">
      <path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z" fill="none" stroke="currentColor" stroke-width="1.6"/>
      <path d="M14 2v6h6" fill="none" stroke="currentColor" stroke-width="1.6"/>
    </svg>
    <div class="doc-meta">
      <div class="doc-name">${escapeHtml(file.original_name || file.file_name)}</div>
      <div class="doc-sub">${file.chunks} chunk${file.chunks === 1 ? "" : "s"} indexed</div>
    </div>`;
  els.docList.appendChild(li);
}

async function uploadFiles(fileList) {
  const files = Array.from(fileList).filter(Boolean);
  if (!files.length) return;

  for (const f of files) {
    if (f.type !== "application/pdf" && !f.name.toLowerCase().endsWith(".pdf")) {
      toast(`"${f.name}" is not a PDF.`, "err");
      return;
    }
    if (f.size > MAX_BYTES) {
      toast(`"${f.name}" exceeds the 20MB limit.`, "err");
      return;
    }
  }

  const conversation = ensureConversation();

  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  form.append("conversation_id", conversation.id);

  toast(`Uploading ${files.length} file${files.length > 1 ? "s" : ""}…`);
  els.dropzone.classList.add("drag");

  try {
    const res = await fetch("/upload", { method: "POST", body: form });
    let data = {};
    try { data = await res.json(); } catch (_) { /* non-JSON / empty body */ }
    if (!res.ok) {
      throw new Error(data.detail || `Upload failed (HTTP ${res.status}).`);
    }
    conversation.documents.push(...(data.files || []));
    conversation.updatedAt = nowIso();
    saveState();
    renderDocuments();
    renderConversations();
    toast(data.message || "Uploaded.", "ok");
  } catch (err) {
    const offline = err instanceof TypeError; // fetch network failure
    toast(offline ? "Upload failed: can't reach the server." : (err.message || "Upload failed."), "err");
  } finally {
    els.dropzone.classList.remove("drag");
    els.fileInput.value = "";
  }
}

/* ----------------------------- events ----------------------------- */

function autoGrow() {
  els.input.style.height = "auto";
  els.input.style.height = Math.min(els.input.scrollHeight, 160) + "px";
}

els.input.addEventListener("input", autoGrow);
els.input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendQuestion(els.input.value);
  }
});
els.sendBtn.addEventListener("click", () => sendQuestion(els.input.value));

els.fileInput.addEventListener("change", (e) => uploadFiles(e.target.files));

["dragenter", "dragover"].forEach((evt) =>
  els.dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    els.dropzone.classList.add("drag");
  })
);
["dragleave", "drop"].forEach((evt) =>
  els.dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    els.dropzone.classList.remove("drag");
  })
);
els.dropzone.addEventListener("drop", (e) => {
  if (e.dataTransfer && e.dataTransfer.files) uploadFiles(e.dataTransfer.files);
});
els.dropzone.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    els.fileInput.click();
  }
});

els.newChatBtn.addEventListener("click", () => {
  createConversation();
  toast("Started a new conversation.");
});

async function handleRename(conversation) {
  const title = await openModal({
    title: "Rename conversation",
    icon: "edit",
    prompt: true,
    defaultValue: conversation.title,
    confirmText: "Save",
  });
  if (title === null) return; // cancelled

  const clean = title.slice(0, 64);
  if (clean === conversation.title) return; // no change

  conversation.title = clean;
  conversation.updatedAt = nowIso();
  saveState();
  renderConversations();
  if (conversation.id === state.activeConversationId && !conversation.messages.length) {
    renderMessages();
  }
  toast("Conversation renamed.", "ok");
}

async function handleDelete(conversation) {
  const confirmed = await openModal({
    title: "Delete conversation",
    message: `Permanently delete <strong>${escapeHtml(conversation.title)}</strong>? This removes its chat history and document list. This can't be undone.`,
    icon: "trash",
    danger: true,
    confirmText: "Delete",
  });
  if (!confirmed) return;

  state.conversations = state.conversations.filter((c) => c.id !== conversation.id);
  if (state.activeConversationId === conversation.id) {
    state.activeConversationId = state.conversations[0]?.id || null;
  }
  if (!state.conversations.length) createConversation();
  saveState();
  renderConversations();
  renderMessages();
  renderDocuments();
  toast("Conversation deleted.", "ok");
}

els.conversationList.addEventListener("click", (e) => {
  const item = e.target.closest(".conversation-item");
  if (!item) return;
  const conversation = state.conversations.find((c) => c.id === item.dataset.id);
  if (!conversation) return;

  const action = e.target.closest("[data-action]")?.dataset.action;
  if (state.busy && (action === "delete" || action === "select")) {
    toast("Please wait for the current answer to finish first.");
    return;
  }

  if (action === "select") {
    state.activeConversationId = conversation.id;
    saveState();
    renderConversations();
    renderMessages();
    renderDocuments();
    els.sidebar.classList.remove("open");
  } else if (action === "rename") {
    handleRename(conversation);
  } else if (action === "delete") {
    handleDelete(conversation);
  }
});

els.messages.addEventListener("click", (e) => {
  const chip = e.target.closest(".chip");
  if (chip) sendQuestion(chip.textContent);
});

els.menuToggle.addEventListener("click", () => els.sidebar.classList.toggle("open"));

loadState();
if (!state.conversations.length) {
  createConversation();
  renderDocuments();
} else {
  renderConversations();
  renderDocuments();
  renderMessages();
}
