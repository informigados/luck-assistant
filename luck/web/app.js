const $ = (selector) => document.querySelector(selector);
const conversation = $("#conversation");
const eventsList = $("#events");
const eventsEmpty = $("#eventsEmpty");
const messageForm = $("#messageForm");
const messageInput = $("#messageInput");
const configForm = $("#configForm");
const shutdownBtn = $("#shutdownBtn");
const voiceBtn = $("#voiceBtn");
const voiceStatus = $("#voiceStatus");
const voiceHint = $("#voiceHint");
const speakReplies = $("#speakReplies");
const continuousVoice = $("#continuousVoice");
const requireWakeWord = $("#requireWakeWord");
const wakeWordAliases = $("#wakeWordAliases");
const aiMode = $("#aiMode");
const ttsProvider = $("#ttsProvider");
const ttsVoice = $("#ttsVoice");
const ttsRate = $("#ttsRate");
const ttsRateValue = $("#ttsRateValue");
const sttProvider = $("#sttProvider");
const sttModelField = $("#sttModelField");
const voiceFiles = $("#voiceFiles");
const previewVoiceBtn = $("#previewVoiceBtn");
const voiceImportStatus = $("#voiceImportStatus");
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const rememberChat = $("#rememberChat");
const exportChat = $("#exportChat");
const resumeChat = $("#resumeChat");
const clearChat = $("#clearChat");
const cancelReply = $("#cancelReply");
const historyStatus = $("#historyStatus");
const historyKey = "luck.chatHistory";
const chatPicker = $("#savedChats");

let chat = [];
let savedChats = [];
let activeChatId = "";
let activeChatRevision = 0;
let chatTitle = "";
let libraryBusy = true;
let writes = Promise.resolve();
let pendingReply = null;
let contextMessages = null;
let historyStatusKey = "";
let chatSessionId = crypto.randomUUID();
let canResumeChat = false;
let replyController = null;
let cancelRequest = null;

let recognition = null;
let listening = false;
let manualStop = false;
let currentWakeWord = "Luck";
let currentRequireWakeWord = true;
let currentTtsProvider = "browser";
let currentSttProvider = "browser";
let voiceCapabilities = null;
let statusTimer = null;
let restartTimer = null;
let microphonePermissionGranted = false;
let voiceRequestInFlight = false;
let configDirty = false;
let configLoaded = false;
let mediaRecorder = null;
let mediaStream = null;
let mediaChunks = [];
let audioContext = null;
let silenceFrame = null;
let offlineDiscard = false;
let composerBusy = false;
let startingListening = false;
let voiceSessionActive = false;
let speaking = false;
let recognitionError = false;
let cancelSpeech = null;
let voiceGeneration = 0;
let voiceUi = ["Verificando"];

function iconButtonLabel(button, text) {
  const label = button.querySelector("span");
  if (label) label.textContent = text;
}

function addMessage(role, text, extraClass = "", sources = []) {
  const follow = conversation.scrollHeight - conversation.scrollTop - conversation.clientHeight < 48;
  const node = document.createElement("div");
  node.className = `message ${role} ${extraClass}`.trim();
  node.dataset.speaker = role === "user" ? "Você" : "Luck";
  node.setAttribute("role", "article");
  node.setAttribute("aria-label", tr(node.dataset.speaker));
  node.textContent = text;
  if (sources.length) {
    const links = document.createElement("div");
    links.className = "sources";
    for (const source of sources) {
      const link = document.createElement("a");
      link.href = source.url;
      link.textContent = (source.title || source.url) + (source.provider ? ` · ${source.provider}` : "");
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      links.append(link);
    }
    node.append(links);
  }
  conversation.appendChild(node);
  if (follow || role === "user") conversation.scrollTop = conversation.scrollHeight;
  updateChatActions();
  return node;
}

function safeSources(sources) {
  if (!Array.isArray(sources)) return [];
  return sources.slice(0, 12).flatMap((source) => {
    if (typeof source?.url !== "string" || source.url.length > 1500) return [];
    try {
      const url = new URL(source.url);
      if (!["https:", "http:"].includes(url.protocol) || url.username || url.password) return [];
      return [{ url: url.href, title: typeof source.title === "string" ? source.title.slice(0, 250) : "",
        provider: typeof source.provider === "string" ? source.provider.slice(0, 60) : "" }];
    } catch { return []; }
  });
}

function addNotice(key, params = {}, extraClass = "") {
  const notice = addMessage("assistant", tr(key, params), extraClass);
  notice.dataset.noticeKey = key;
  notice.dataset.noticeParams = JSON.stringify(params);
}

function setHistoryStatus(key) {
  historyStatusKey = key;
  historyStatus.textContent = tr(key);
  historyStatus.hidden = !key;
}

function updateChatActions() {
  const locked = libraryBusy || composerBusy || voiceRequestInFlight || startingListening || voiceSessionActive || speaking;
  exportChat.disabled = chat.length === 0;
  clearChat.disabled = locked || !conversation.childElementCount;
  resumeChat.hidden = !canResumeChat || aiMode.value === "off";
  resumeChat.disabled = locked;
  cancelReply.hidden = !replyController;
  $("#retryReply").hidden = !pendingReply;
  $("#retryReply").disabled = locked;
  $("#newChat").disabled = locked;
  chatPicker.disabled = locked || !savedChats.length;
  rememberChat.disabled = locked;
  $("#renameChat").disabled = locked || !activeChatId;
  $("#deleteChat").disabled = locked || !activeChatId;
  $("#backupChats").disabled = locked || !savedChats.length;
  $("#importChats").disabled = locked;
  $("#chatRetention").disabled = locked;
  $("#contextUsage").hidden = contextMessages === null;
  $("#contextUsage").textContent = tr("Contexto usado nesta sessão: {count}/12 mensagens.", { count: contextMessages ?? 0 });
}

function refreshChatPicker() {
  const first = new Option(tr("Conversa atual"), "", false, !activeChatId);
  chatPicker.replaceChildren(first, ...savedChats.map((item) => new Option(item.title, item.id)));
  chatPicker.value = activeChatId;
  updateChatActions();
}

function saveChat() {
  if (!rememberChat.checked || !activeChatId) return writes;
  const record = {
    id: activeChatId, title: chatTitle, updatedAt: new Date().toISOString(),
    messages: boundedMessages(chat.map(message => ({ ...message, text: message.text.slice(0, 20_000) }))),
  };
  writes = writes.catch(() => {}).then(() => conversationLibrary.save(record, activeChatRevision)).then(async () => {
    activeChatRevision = record.revision;
    savedChats = await conversationLibrary.list();
    refreshChatPicker();
  });
  writes.catch(() => setHistoryStatus("O navegador não conseguiu acessar o histórico local."));
  return writes;
}

function addChatMessage(role, text, extraClass = "", sources = []) {
  const message = { role, text, time: new Date().toISOString(), sources: safeSources(sources) };
  chat.push(message);
  if (rememberChat.checked) saveChat();
  addMessage(role, text, extraClass, message.sources);
  updateChatActions();
}

function displayChat(record) {
  activeChatId = record?.id || "";
  activeChatRevision = record ? record.revision || 1 : 0;
  chatTitle = record?.title || "";
  rememberChat.checked = Boolean(record);
  chat = record?.messages.slice() || [];
  canResumeChat = Boolean(chat.length);
  pendingReply = null;
  contextMessages = null;
  chatSessionId = crypto.randomUUID();
  conversation.replaceChildren();
  for (const message of chat) addMessage(message.role, message.text, "", safeSources(message.sources));
  refreshChatPicker();
}

async function pruneChats(days) {
  if (!days) return;
  const olderThan = new Date(Date.now() - days * 86400000).toISOString();
  await conversationLibrary.prune(olderThan);
}

async function restoreChat() {
  try {
    const stored = localStorage.getItem(historyKey);
    const retention = Number(readPreference("luck.chatRetention") || 0);
    if ([0, 30, 90].includes(retention)) {
      $("#chatRetention").value = String(retention);
      await pruneChats(retention);
    }
    if (stored) {
      const messages = JSON.parse(stored);
      if (!Array.isArray(messages)) throw new TypeError("Invalid history");
      const migrated = importConversations({ version: 1, messages }, tr("Conversa importada"))[0];
      await conversationLibrary.save(migrated);
      localStorage.removeItem(historyKey);
    }
    savedChats = await conversationLibrary.list();
    displayChat(savedChats[0]);
  } catch {
    setHistoryStatus("O navegador não conseguiu acessar o histórico local.");
  } finally {
    libraryBusy = false;
    setComposerBusy(composerBusy);
  }
}

async function libraryAction(operation) {
  libraryBusy = true;
  setComposerBusy(composerBusy);
  try {
    await writes.catch(() => {});
    await operation();
    savedChats = await conversationLibrary.list();
  } catch (error) {
    addNotice("Erro: {error}", { error: error.message }, "waiting");
  } finally {
    libraryBusy = false;
    refreshChatPicker();
    setComposerBusy(composerBusy);
  }
}

rememberChat.addEventListener("change", async () => {
  const checked = rememberChat.checked;
  await libraryAction(async () => {
    if (checked) {
      if (savedChats.length >= maxStoredChats) {
        rememberChat.checked = false;
        throw new Error(tr("Limite de conversas salvas atingido."));
      }
      activeChatId = crypto.randomUUID();
      activeChatRevision = 0;
      chatTitle = chat.find(message => message.role === "user")?.text.trim().slice(0, 80) || tr("Nova conversa");
      try { await saveChat(); } catch (error) {
        activeChatId = "";
        rememberChat.checked = false;
        throw error;
      }
    } else if (activeChatId) {
      if (!window.confirm(tr("Remover a cópia salva desta conversa?"))) {
        rememberChat.checked = true;
        return;
      }
      try { await conversationLibrary.remove(activeChatId); } catch (error) {
        rememberChat.checked = true;
        throw error;
      }
      activeChatId = "";
    }
  });
});

function mayLeaveChat() {
  return activeChatId || !chat.length || window.confirm(tr("Sair desta conversa sem salvar?"));
}

chatPicker.addEventListener("change", () => {
  const picked = chatPicker.value;
  if (!mayLeaveChat()) { refreshChatPicker(); return; }
  libraryAction(() => displayChat(savedChats.find(item => item.id === picked)));
});
$("#newChat").addEventListener("click", () => {
  if (mayLeaveChat()) libraryAction(() => displayChat());
});
$("#renameChat").addEventListener("click", () => {
  const title = window.prompt(tr("Nome da conversa"), chatTitle)?.trim().slice(0, 100);
  if (!title) return;
  libraryAction(async () => {
    const old = chatTitle;
    chatTitle = title;
    try { await saveChat(); } catch (error) { chatTitle = old; throw error; }
  });
});
$("#deleteChat").addEventListener("click", () => {
  if (!window.confirm(tr("Excluir esta conversa salva?"))) return;
  libraryAction(async () => {
    await conversationLibrary.remove(activeChatId);
    displayChat();
  });
});
$("#chatRetention").addEventListener("change", (event) => {
  const days = Number(event.target.value);
  const old = readPreference("luck.chatRetention") || "0";
  if (days && !window.confirm(tr("Aplicar a retenção e excluir conversas antigas?"))) {
    event.target.value = old;
    return;
  }
  libraryAction(async () => {
    await pruneChats(days);
    localStorage.setItem("luck.chatRetention", String(days));
    savedChats = await conversationLibrary.list();
    if (activeChatId && !savedChats.some(item => item.id === activeChatId)) displayChat();
  });
});

clearChat.addEventListener("click", async () => {
  if (!window.confirm(tr("Limpar a conversa e apagar a cópia deste navegador?"))) return;
  setComposerBusy(true);
  canResumeChat = false;
  chat = [];
  conversation.replaceChildren();
  pendingReply = null;
  let saved = false;
  contextMessages = null;
  try {
    await saveChat();
    saved = true;
    await api("/api/conversation/reset", {
      method: "POST",
      body: JSON.stringify({ session_id: chatSessionId }),
    });
    if (saved) setHistoryStatus("Conversa limpa.");
  } catch {
    if (saved) setHistoryStatus("A conversa local foi limpa. O servidor não confirmou a limpeza do contexto anterior.");
    else addNotice("O servidor não confirmou a limpeza do contexto anterior.", {}, "waiting");
  } finally {
    chatSessionId = crypto.randomUUID();
    setComposerBusy(false);
    messageInput.focus();
  }
});

resumeChat.addEventListener("click", async () => {
  if (!canResumeChat || !window.confirm(tr("Usar as mensagens recentes do histórico como contexto da IA?"))) return;
  setComposerBusy(true);
  try {
    const messages = chat.filter(message => message.text.trim()).slice(-12)
      .map(message => ({ role: message.role, content: message.text.slice(0, 8000) }));
    await api("/api/conversation/resume", {
      method: "POST", body: JSON.stringify({ session_id: chatSessionId, messages }),
    });
    canResumeChat = false;
    contextMessages = messages.length;
    setHistoryStatus("A conversa foi retomada. A IA usará as mensagens recentes nas próximas respostas.");
  } catch (error) {
    addNotice("Erro: {error}", { error: error.message }, "waiting");
  } finally {
    setComposerBusy(false);
    messageInput.focus();
  }
});

cancelReply.addEventListener("click", () => {
  if (!replyController || cancelRequest) return;
  cancelRequest = api("/api/conversation/cancel", {
    method: "POST", body: JSON.stringify({ session_id: chatSessionId }), signal: AbortSignal.timeout(3000),
  }).catch(() => {});
  replyController?.abort();
  if (voiceSessionActive || voiceRequestInFlight || speaking) stopVoiceSession();
});

function exportConversations(records) {
  const content = JSON.stringify({ version: 2, conversations: records }, null, 2);
  const url = URL.createObjectURL(new Blob([content], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `luck-${new Date().toISOString().slice(0, 10)}.json`;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

exportChat.addEventListener("click", () => exportConversations([{
  title: chatTitle || tr("Conversa atual"), messages: boundedMessages(chat.map(
    message => ({ ...message, text: message.text.slice(0, 20_000) }),
  )),
}]));
$("#backupChats").addEventListener("click", () => libraryAction(async () => exportConversations(await conversationLibrary.list())));
$("#importChats").addEventListener("click", () => $("#conversationFile").click());
$("#conversationFile").addEventListener("change", (event) => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  libraryAction(async () => {
    if (file.size > maxBackupBytes) throw new Error(tr("Backup grande demais."));
    const records = importConversations(JSON.parse(await file.text()), tr("Conversa importada"));
    if (savedChats.length + records.length > maxStoredChats) throw new Error(tr("Limite de conversas salvas atingido."));
    await conversationLibrary.addAll(records);
    if (!chat.length) displayChat(records[0]);
    setHistoryStatus("Conversas importadas.");
  });
});

async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("X-Requested-With", "LuckFrontend");
  const body = options.body;
  if (body && !(body instanceof FormData) && !(body instanceof Blob) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(path, { ...options, headers, signal: options.signal || AbortSignal.timeout(path.includes("transcribe") ? 300000 : 150000) });
  if (!response.ok) {
    let message = tr("Falha HTTP {status}", { status: response.status });
    try {
      const payload = await response.json();
      if (typeof payload.error === "string") message = tr(payload.error);
    } catch {
      // O backend pode ter sido encerrado durante a resposta.
    }
    throw new Error(message);
  }
  return response.json();
}

function updateEvents(events) {
  const eventLabels = {
    config: "Configurações", chat: "Conversa", chat_off: "Sem IA", status: "Status", time: "Hora", date: "Data",
    open_path: "Abrir arquivo ou pasta", open_app: "Abrir aplicativo", find: "Busca local",
    web_search: "Pesquisa web", web_search_error: "Falha na pesquisa web", shutdown: "Encerrar",
  };
  const recent = [...events].reverse();
  eventsList.replaceChildren(
    ...recent.map((event) => {
      const item = document.createElement("li");
      const title = document.createElement("strong");
      title.textContent = `${event.time} · ${tr(eventLabels[event.type] || event.type)}`;
      const body = document.createElement("span");
      body.textContent = tr(event.message);
      item.append(title, body);
      return item;
    }),
  );
  $("#eventsCount").textContent = String(recent.length);
  eventsEmpty.hidden = recent.length > 0;
}

function aiModeLabel(config) {
  if (config.ai_mode === "off") return tr("Sem IA");
  if (config.ai_mode === "online") return `Online · ${config.online_ai_model}`;
  return config.ollama_model === "auto" ? "Local · Ollama auto" : `Local · ${config.ollama_model}`;
}

function populateConfig(config) {
  $("#wakeWord").value = config.wake_word;
  wakeWordAliases.value = (config.wake_word_aliases || []).join(", ");
  requireWakeWord.checked = Boolean(config.require_wake_word);
  $("#ollamaUrl").value = config.ollama_url;
  $("#ollamaModel").value = config.ollama_model;
  aiMode.value = config.ai_mode;
  $("#responseStyle").value = config.response_style || "adaptive";
  $("#onlineAiUrl").value = config.online_ai_url;
  $("#onlineAiModel").value = config.online_ai_model;
  $("#onlineAiKeyEnv").value = config.online_ai_key_env;
  ttsProvider.value = config.tts_provider;
  currentTtsProvider = config.tts_provider;
  ttsRate.value = config.tts_rate;
  ttsRateValue.value = config.tts_rate;
  sttProvider.value = config.stt_provider;
  currentSttProvider = config.stt_provider;
  $("#sttModel").value = config.stt_model;
  speakReplies.checked = Boolean(config.speak_replies);
  continuousVoice.checked = Boolean(config.continuous_voice);
  $("#searchRoot").value = config.search_root;
  $("#maxSearchResults").value = config.max_search_results;
  updateConditionalFields();
  renderVoiceOptions(config.tts_voice);
  configLoaded = true;
  configDirty = false;
}

async function loadStatus(forceConfig = false) {
  let status;
  try {
    status = await api("/api/status");
  } catch {
    $("#statusText").textContent = tr("Indisponível");
    $("#statusPulse").classList.add("offline");
    updateVoiceUi("Erro", "Servidor indisponível. Tentando reconectar.");
    return null;
  }
  currentWakeWord = status.wake_word;
  currentRequireWakeWord = status.config.require_wake_word;
  $("#statusText").textContent = tr(status.running ? "Ativo" : "Parado");
  $("#statusPulse").classList.toggle("offline", !status.running);
  $("#wakeWordLabel").textContent = status.config.require_wake_word ? status.wake_word : tr("Livre");
  $("#activationModeLabel").textContent = tr(status.config.require_wake_word ? "Obrigatória" : "Livre");
  $("#modelLabel").textContent = aiModeLabel(status.config);
  updateEvents(status.events || []);

  if (forceConfig || !configLoaded || (!configDirty && !configForm.contains(document.activeElement))) {
    if (!listening && !voiceRequestInFlight && !speaking) populateConfig(status.config);
  }
  return status;
}

async function streamMessage(text, onChunk, signal, requestId, retry) {
  const response = await fetch("/api/message/stream", {
    method: "POST", headers: { "Content-Type": "application/json", "X-Requested-With": "LuckFrontend" },
    body: JSON.stringify({ text, locale, session_id: chatSessionId, request_id: requestId, retry }),
    signal: AbortSignal.any([signal, AbortSignal.timeout(150000)]),
  });
  if (!response.ok) throw new Error(tr("Falha HTTP {status}", { status: response.status }));
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let pending = "";
  let result = null;
  try {
    while (true) {
      const { value, done } = await reader.read();
      pending += decoder.decode(value, { stream: !done });
      const lines = pending.split("\n");
      pending = lines.pop();
      for (const line of lines) {
        if (!line.trim()) continue;
        const item = JSON.parse(line);
        if (item.error) throw new Error(item.error);
        if (item.chunk) onChunk(item.chunk);
        if (item.result) result = item.result;
      }
      if (done) break;
    }
  } finally { reader.releaseLock(); }
  if (!result) throw new Error(tr("A conexão foi interrompida antes de concluir a resposta."));
  return result;
}

async function sendMessage(text, onChunk = () => {}, retryId = null) {
  canResumeChat = false;
  pendingReply = null;
  const requestId = retryId || crypto.randomUUID();
  const controller = new AbortController();
  replyController = controller;
  if (!retryId) addChatMessage("user", text);
  const loadingMessage = addMessage("assistant", tr("Processando…"), "waiting loading");
  loadingMessage.setAttribute("aria-live", "off");
  loadingMessage.setAttribute("aria-hidden", "true");
  setComposerBusy(true);
  try {
    let streamed = "";
    const result = await streamMessage(text, (chunk) => {
      const follow = conversation.scrollHeight - conversation.scrollTop - conversation.clientHeight < 48;
      streamed += chunk;
      loadingMessage.textContent = streamed;
      loadingMessage.classList.remove("loading", "waiting");
      if (follow) conversation.scrollTop = conversation.scrollHeight;
      onChunk(chunk);
    }, controller.signal, requestId, Boolean(retryId));
    replyController = null;
    updateChatActions();
    loadingMessage.remove();
    if (result.retryable || result.action === "busy" || result.action === "canceled") {
      pendingReply = { text, id: requestId };
      if (result.response) addNotice("Erro: {error}", { error: result.response }, "waiting");
      else addNotice("Resposta cancelada.");
      return null;
    }
    addChatMessage("assistant", result.response, result.activated ? "" : "waiting", result.sources);
    if (Number.isInteger(result.context_messages)) contextMessages = result.context_messages;
    if (result.reply_limited) addNotice("A resposta atingiu o limite de geração.");
    loadStatus().catch(() => {});
    return result;
  } catch (error) {
    loadingMessage.remove();
    pendingReply = { text, id: requestId };
    if (controller.signal.aborted) addNotice("Resposta cancelada.");
    else addNotice("Erro: {error}", { error: error.message }, "waiting");
    return null;
  } finally {
    await cancelRequest;
    cancelRequest = null;
    replyController = null;
    setComposerBusy(false);
  }
}

$("#retryReply").addEventListener("click", () => {
  if (pendingReply) sendMessage(pendingReply.text, undefined, pendingReply.id);
});

function setComposerBusy(isBusy) {
  composerBusy = isBusy;
  $("#requestStatus").textContent = isBusy ? tr("Processando…") : "";
  const busy = libraryBusy || isBusy || voiceRequestInFlight || speaking;
  messageInput.readOnly = busy;
  messageForm.querySelector('button[type="submit"]').disabled = busy;
  document.querySelectorAll("[data-command-key]").forEach((button) => { button.disabled = busy; });
  voiceBtn.disabled = startingListening || busy || !voiceAvailable();
  $("#stopVoiceBtn").disabled = !(voiceSessionActive || listening || speaking || voiceRequestInFlight || startingListening);
  updateChatActions();
}

function voiceAvailable() {
  if (currentSttProvider === "whisper") {
    return Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder && voiceCapabilities?.stt?.whisper?.available);
  }
  return Boolean(SpeechRecognition);
}

function cleanSpeechText(text) {
  return text.replace(/[`*_#>-]/g, "").replace(/\s+/g, " ").trim();
}

function speakBrowser(text) {
  if (!("speechSynthesis" in window)) return Promise.resolve();
  const clean = cleanSpeechText(text);
  if (!clean) return Promise.resolve();
  window.speechSynthesis.cancel();
  return new Promise((resolve) => {
    const utterance = new SpeechSynthesisUtterance(clean);
    utterance.lang = locale;
    utterance.rate = Math.max(0.5, Math.min(1.5, 1 + Number(ttsRate.value) * 0.05));
    const voices = window.speechSynthesis.getVoices();
    const selected = voices.find((voice) => voice.name === ttsVoice.value) ||
      voices.find((voice) => voice.lang === locale) ||
      voices.find((voice) => voice.lang.split("-")[0] === locale.split("-")[0]);
    if (selected) utterance.voice = selected;
    let finished = false;
    const finish = () => {
      if (finished) return;
      finished = true;
      window.clearTimeout(timeout);
      cancelSpeech = null;
      resolve();
    };
    const timeout = window.setTimeout(() => { window.speechSynthesis.cancel(); finish(); }, Math.max(60000, clean.length * 130));
    cancelSpeech = () => { window.speechSynthesis.cancel(); finish(); };
    utterance.addEventListener("end", finish, { once: true });
    utterance.addEventListener("error", finish, { once: true });
    window.speechSynthesis.speak(utterance);
  });
}

async function speakResponse(text) {
  speaking = true;
  stopListening(true);
  updateVoiceUi("Respondendo", "Luck está falando. O microfone está pausado para evitar eco.");
  setComposerBusy(composerBusy);
  try {
    if (currentTtsProvider === "browser") return await speakBrowser(text);
    await api("/api/voice/speak", {
      method: "POST",
      body: JSON.stringify({
        text,
        tts_provider: ttsProvider.value,
        tts_voice: ttsVoice.value,
        tts_rate: Number(ttsRate.value),
      }),
    });
  } catch (error) {
    addNotice("Não consegui reproduzir a voz: {error}", { error: error.message }, "waiting");
  } finally {
    speaking = false;
    updateVoiceUi("Pronto");
    setComposerBusy(composerBusy);
  }
}

function updateVoiceUi(state, detail = "", params = {}) {
  voiceUi = [state, detail, params];
  voiceStatus.textContent = tr(state);
  $("#voiceStateLabel").textContent = tr(state);
  $("#voiceStrip").classList.toggle("listening", state.startsWith("Ouvindo"));
  const fallback = currentRequireWakeWord
    ? tr("Clique em Falar e diga: {wake} status.", { wake: currentWakeWord })
    : tr("Clique em Falar e diga qualquer comando.");
  voiceHint.textContent = detail ? tr(detail, params) : fallback;
  voiceBtn.classList.toggle("listening", listening);
  voiceBtn.setAttribute("aria-pressed", String(listening));
  iconButtonLabel(voiceBtn, tr(listening ? "Ouvindo" : "Falar"));
}

function setupBrowserRecognition() {
  if (!SpeechRecognition || recognition) return;
  recognition = new SpeechRecognition();
  recognition.lang = locale;
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;

  recognition.addEventListener("start", () => {
    recognitionError = false;
    listening = true;
    updateVoiceUi("Ouvindo", currentRequireWakeWord ? "Diga uma frase com {wake}." : "Diga seu comando.", { wake: currentWakeWord });
  });
  recognition.addEventListener("result", (event) => {
    const transcript = Array.from(event.results).map((result) => result[0]?.transcript || "").join(" ").trim();
    if (transcript) updateVoiceUi("Ouvindo", transcript);
    const finalText = [];
    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      if (event.results[index].isFinal) finalText.push(event.results[index][0]?.transcript || "");
    }
    const finalPhrase = finalText.join(" ").trim();
    if (finalPhrase && !voiceRequestInFlight) {
      manualStop = true;
      recognition.stop();
      handleVoiceMessage(finalPhrase);
    }
  });
  recognition.addEventListener("error", (event) => {
    listening = false;
    if (event.error === "aborted") return;
    recognitionError = true;
    if (event.error !== "no-speech") {
      voiceSessionActive = false;
      manualStop = true;
    }
    const messages = {
      "not-allowed": "Permita o microfone no navegador.",
      "service-not-allowed": "Permita o microfone no navegador.",
      "no-speech": "Não ouvi fala suficiente.",
      "audio-capture": "Não encontrei um microfone ativo.",
      network: "Serviço de voz do navegador indisponível. Tente o Chrome ou selecione Whisper offline nas configurações.",
    };
    updateVoiceUi("Erro", messages[event.error] || "Erro de voz: {error}", { error: event.error });
  });
  recognition.addEventListener("end", () => {
    listening = false;
    if (!recognitionError && !voiceRequestInFlight && !speaking) updateVoiceUi("Pronto");
    if (voiceSessionActive && continuousVoice.checked && !manualStop && !voiceRequestInFlight) scheduleVoiceRestart();
    setComposerBusy(composerBusy);
  });
}

async function requestMicrophonePermission() {
  if (microphonePermissionGranted) return true;
  if (!navigator.mediaDevices?.getUserMedia) return false;
  updateVoiceUi("Aguardando", "Aguardando permissão do microfone.");
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((track) => track.stop());
    microphonePermissionGranted = true;
    return true;
  } catch (error) {
    const noDevice = ["NotFoundError", "DevicesNotFoundError", "NotReadableError"].includes(error.name);
    updateVoiceUi("Erro", noDevice ? "Não encontrei um microfone disponível." : "Permita o microfone no navegador.");
    return false;
  }
}

async function startListening(silent = false) {
  if (listening || startingListening || voiceRequestInFlight || speaking || composerBusy || !voiceAvailable()) return;
  startingListening = true;
  const generation = voiceGeneration;
  setComposerBusy(composerBusy);
  window.clearTimeout(restartTimer);
  try {
    const allowed = await requestMicrophonePermission();
    if (!allowed || generation !== voiceGeneration) return;
    voiceSessionActive = true;
    manualStop = false;
    if (!silent) addNotice("Microfone ativado. Pode falar agora.", {}, "waiting");
    if (currentSttProvider === "whisper") {
      await startOfflineListening();
      return;
    }
    window.speechSynthesis?.cancel();
    recognition.lang = locale;
    recognition.start();
  } catch (error) {
    voiceSessionActive = false;
    cleanupOfflineAudio();
    updateVoiceUi("Erro", error.message);
  } finally {
    startingListening = false;
    setComposerBusy(composerBusy);
  }
}

async function startOfflineListening() {
  const generation = voiceGeneration;
  mediaStream = await navigator.mediaDevices.getUserMedia({
    audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  });
  if (generation !== voiceGeneration) { cleanupOfflineAudio(); return; }
  mediaChunks = [];
  offlineDiscard = false;
  const preferredType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "";
  mediaRecorder = new MediaRecorder(mediaStream, preferredType ? { mimeType: preferredType } : undefined);
  mediaRecorder.addEventListener("dataavailable", (event) => {
    if (event.data.size) mediaChunks.push(event.data);
  });
  mediaRecorder.addEventListener("stop", processOfflineRecording, { once: true });
  mediaRecorder.start(250);
  listening = true;
  updateVoiceUi("Ouvindo offline", "Fale normalmente; o envio ocorre após uma breve pausa.");
  monitorSilence(mediaStream);
}

function monitorSilence(stream) {
  audioContext = new AudioContext();
  const source = audioContext.createMediaStreamSource(stream);
  const analyser = audioContext.createAnalyser();
  analyser.fftSize = 1024;
  source.connect(analyser);
  const samples = new Uint8Array(analyser.fftSize);
  const startedAt = performance.now();
  let speechDetected = false;
  let lastSoundAt = startedAt;
  const inspect = () => {
    if (!listening || !mediaRecorder) return;
    analyser.getByteTimeDomainData(samples);
    let energy = 0;
    for (const sample of samples) {
      const normalized = (sample - 128) / 128;
      energy += normalized * normalized;
    }
    const rms = Math.sqrt(energy / samples.length);
    const now = performance.now();
    if (rms > 0.025) {
      speechDetected = true;
      lastSoundAt = now;
    }
    if ((speechDetected && now - lastSoundAt > 1200) || now - startedAt > 20000) {
      stopListening(!speechDetected);
      return;
    }
    silenceFrame = requestAnimationFrame(inspect);
  };
  silenceFrame = requestAnimationFrame(inspect);
}

async function processOfflineRecording() {
  const mimeType = mediaRecorder?.mimeType || "audio/webm";
  cleanupOfflineAudio();
  if (offlineDiscard || !mediaChunks.length) {
    updateVoiceUi("Pronto");
    if (voiceSessionActive && continuousVoice.checked) scheduleVoiceRestart();
    return;
  }
  const blob = new Blob(mediaChunks, { type: mimeType });
  if (blob.size < 1000) {
    updateVoiceUi("Erro", "Não ouvi fala suficiente.");
    if (voiceSessionActive && continuousVoice.checked) scheduleVoiceRestart();
    return;
  }
  voiceRequestInFlight = true;
  const generation = voiceGeneration;
  setComposerBusy(true);
  updateVoiceUi("Transcrevendo", "Processando a fala localmente com Whisper.");
  try {
    const result = await api(`/api/voice/transcribe?locale=${encodeURIComponent(locale)}`, {
      method: "POST",
      headers: { "Content-Type": blob.type || "audio/webm" },
      body: blob,
    });
    voiceRequestInFlight = false;
    if (generation !== voiceGeneration) return;
    if (result.text) {
      await handleVoiceMessage(result.text);
    } else {
      updateVoiceUi("Erro", "Não consegui reconhecer uma frase.");
    }
  } catch (error) {
    voiceRequestInFlight = false;
    voiceSessionActive = false;
    updateVoiceUi("Erro", error.message);
    addMessage("assistant", error.message, "waiting");
  } finally {
    voiceRequestInFlight = false;
    setComposerBusy(false);
    if (voiceSessionActive && continuousVoice.checked) scheduleVoiceRestart();
  }
}

function cleanupOfflineAudio() {
  listening = false;
  if (silenceFrame) cancelAnimationFrame(silenceFrame);
  silenceFrame = null;
  mediaStream?.getTracks().forEach((track) => track.stop());
  mediaStream = null;
  audioContext?.close();
  audioContext = null;
  mediaRecorder = null;
}

function stopListening(discard = false) {
  manualStop = true;
  if (mediaRecorder) {
    offlineDiscard = discard;
    if (mediaRecorder.state !== "inactive") mediaRecorder.stop();
    return;
  }
  if (recognition && listening) {
    if (discard) recognition.abort();
    else recognition.stop();
  }
  listening = false;
  updateVoiceUi("Pronto");
}

function scheduleVoiceRestart() {
  window.clearTimeout(restartTimer);
  restartTimer = window.setTimeout(() => {
    if (voiceSessionActive && continuousVoice.checked) startListening(true);
  }, 600);
}

async function handleVoiceMessage(text) {
  voiceRequestInFlight = true;
  const generation = voiceGeneration;
  updateVoiceUi("Processando", "Preparando sua resposta…");
  let buffer = "";
  let hadChunks = false;
  let playback = Promise.resolve();
  const enqueue = (phrase) => {
    playback = playback.then(() => {
      if (generation === voiceGeneration && speakReplies.checked) return speakResponse(phrase);
    });
  };
  try {
    const result = await sendMessage(text, (chunk) => {
      hadChunks = true;
      buffer += chunk;
      const boundary = buffer.match(/^([\s\S]*?[.!?](?:\s|$))/);
      if (boundary && boundary[1].trim().length > 15) {
        enqueue(boundary[1]);
        buffer = buffer.slice(boundary[1].length);
      }
    });
    if (hadChunks && result) {
      if (buffer.trim()) enqueue(buffer);
      await playback;
    } else if (generation === voiceGeneration && result?.activated && result.response && speakReplies.checked && !result.shutdown) await speakResponse(result.response);
    if (!result || result.shutdown) voiceSessionActive = false;
  } finally {
    voiceRequestInFlight = false;
    manualStop = !voiceSessionActive;
    setComposerBusy(false);
    if (voiceSessionActive && continuousVoice.checked) scheduleVoiceRestart();
    else if (generation === voiceGeneration) updateVoiceUi("Pronto");
  }
}

function updateConditionalFields() {
  document.querySelectorAll("[data-ai-mode]").forEach((group) => {
    group.hidden = group.dataset.aiMode !== aiMode.value;
  });
  const hints = {
    local: "Quando o Ollama roda neste computador, a conversa por IA fica local.",
    online: "As mensagens serão enviadas ao provedor configurado.",
    off: "Somente comandos locais reconhecidos ficam disponíveis.",
  };
  $("#aiPrivacyHint").textContent = tr(hints[aiMode.value] || hints.local);
  $("#replyLengthField").hidden = aiMode.value === "off";
  $("#replyLengthHint").hidden = aiMode.value === "off";
  sttModelField.hidden = sttProvider.value !== "whisper";
  $("#whisperTools").hidden = sttProvider.value !== "whisper";
  document.dispatchEvent(new Event("luck-whisper-settings-change"));
  currentSttProvider = sttProvider.value;
  currentTtsProvider = ttsProvider.value;
  renderVoiceOptions(ttsVoice.value);
  updateVoiceUi(voiceAvailable() ? "Pronto" : "Indisponível");
  setComposerBusy(composerBusy);
}

$("#testOllama").addEventListener("click", async () => {
  const label = $("#ollamaConnectionStatus");
  const button = $("#testOllama");
  label.hidden = false;
  if (configDirty) {
    label.textContent = tr("Salve as configurações para testar o endereço atual.");
    return;
  }
  button.disabled = true;
  label.textContent = tr("Verificando conexão com Ollama…");
  let result;
  try {
    result = await api("/api/ai/local/models", { method: "POST", body: "{}" });
  } catch {
    result = { connected: false, models: [] };
  } finally {
    button.disabled = false;
  }
  $("#localModelSuggestions").replaceChildren(...result.models.map((model) => new Option(model, model)));
  const message = !result.connected ? "Não consegui conectar ao Ollama. Abra o Ollama ou confira o endereço."
    : result.models.length ? "Ollama conectado. Selecione um dos modelos disponíveis ou use auto."
    : "O Ollama respondeu, mas ainda precisa de um modelo.";
  label.textContent = tr(message);
});

function browserVoices() {
  return window.speechSynthesis?.getVoices().map((voice) => ({
    id: voice.name,
    name: `${voice.name} · ${voice.lang}`,
  })) || [];
}

function renderVoiceOptions(selected = "") {
  const provider = ttsProvider.value;
  let voices = [];
  if (provider === "browser") voices = browserVoices();
  if (provider === "windows") voices = voiceCapabilities?.tts?.windows?.voices || [];
  if (provider === "piper") voices = voiceCapabilities?.tts?.piper?.voices || [];
  const automatic = document.createElement("option");
  automatic.value = "";
  automatic.textContent = tr(voices.length ? "Automática" : "Nenhuma voz disponível");
  ttsVoice.replaceChildren(
    automatic,
    ...voices.map((voice) => {
      const option = document.createElement("option");
      option.value = voice.id;
      option.textContent = voice.name || voice.id;
      return option;
    }),
  );
  if ([...ttsVoice.options].some((option) => option.value === selected)) ttsVoice.value = selected;
  else if (selected) {
    const pending = document.createElement("option");
    pending.value = selected;
    pending.textContent = tr("{voice} · seleção salva", { voice: selected });
    ttsVoice.append(pending);
    ttsVoice.value = selected;
  }
}

function renderCapabilityOptions() {
  if (voiceCapabilities) {
    const whisper = voiceCapabilities.stt.whisper.available;
    sttProvider.querySelector('option[value="whisper"]').textContent = tr(whisper
      ? "Whisper offline"
      : "Whisper offline — instalar");
    const piper = voiceCapabilities.tts.piper;
    ttsProvider.querySelector('option[value="piper"]').textContent = tr(piper.available
      ? "Piper offline"
      : "Piper offline — configurar");
  }
}

async function loadVoiceCapabilities() {
  try {
    voiceCapabilities = await api("/api/voice/capabilities");
    renderCapabilityOptions();
    renderVoiceOptions(ttsVoice.value);
    if (!listening && !voiceRequestInFlight && !speaking) updateVoiceUi(voiceAvailable() ? "Pronto" : "Indisponível");
    setComposerBusy(composerBusy);
  } catch (error) {
    voiceImportStatus.textContent = tr("Não consegui verificar as vozes: {error}", { error: error.message });
  }
}

document.querySelectorAll(".panel-tab").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".panel-tab").forEach((tab) => {
      const selected = tab === button;
      tab.classList.toggle("active", selected);
      tab.setAttribute("aria-selected", String(selected));
      tab.tabIndex = selected ? 0 : -1;
    });
    document.querySelectorAll(".inspector-panel").forEach((panel) => {
      const selected = panel.id === button.dataset.panelTarget;
      panel.hidden = !selected;
      panel.classList.toggle("active", selected);
    });
  });
  button.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const tabs = [...document.querySelectorAll(".panel-tab")];
    const step = event.key === "ArrowLeft" ? -1 : 1;
    const next = (tabs.indexOf(button) + step + tabs.length) % tabs.length;
    const target = event.key === "Home" ? tabs[0] : event.key === "End" ? tabs.at(-1) : tabs[next];
    target.click();
    target.focus();
  });
});

document.querySelectorAll("[data-command-key]").forEach((button) => {
  button.addEventListener("click", () => {
    const prefix = currentRequireWakeWord ? `${currentWakeWord} ` : "";
    const commands = {
      status: `${prefix}status`,
      time: `${prefix}que horas são`,
      downloads: `${prefix}abrir pasta downloads`,
      search: `${prefix}pesquisar `,
    };
    messageInput.value = commands[button.dataset.commandKey] || "";
    messageInput.focus();
    if (button.dataset.fillOnly !== "true") messageForm.requestSubmit();
  });
});

messageForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (composerBusy || voiceRequestInFlight || speaking) return;
  stopListening(true);
  const text = messageInput.value.trim();
  if (!text) return;
  messageInput.value = "";
  const result = await sendMessage(text);
  if (result?.activated && result.response && speakReplies.checked && !result.shutdown) await speakResponse(result.response);
  if (result?.shutdown) stopVoiceSession();
  else if (voiceSessionActive && continuousVoice.checked) scheduleVoiceRestart();
});

configForm.addEventListener("input", () => {
  configDirty = true;
});
configForm.addEventListener("change", updateConditionalFields);
aiMode.addEventListener("change", updateConditionalFields);
ttsProvider.addEventListener("change", updateConditionalFields);
sttProvider.addEventListener("change", () => {
  stopVoiceSession();
  updateConditionalFields();
});
ttsRate.addEventListener("input", () => {
  ttsRateValue.value = ttsRate.value;
});

configForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(configForm).entries());
  payload.max_search_results = Number(payload.max_search_results || 25);
  payload.tts_rate = Number(payload.tts_rate || 0);
  payload.require_wake_word = requireWakeWord.checked;
  payload.speak_replies = speakReplies.checked;
  payload.continuous_voice = continuousVoice.checked;
  payload.wake_word_aliases = wakeWordAliases.value.replaceAll("\n", ",").split(",").map((item) => item.trim()).filter(Boolean);
  try {
    await api("/api/config", { method: "POST", body: JSON.stringify(payload) });
    configDirty = false;
    addNotice("Configurações salvas.");
    await loadStatus(true);
    await loadVoiceCapabilities();
  } catch (error) {
    addNotice("Erro ao salvar: {error}", { error: error.message }, "waiting");
  }
});

voiceFiles.addEventListener("change", async () => {
  if (!voiceFiles.files.length) return;
  const form = new FormData();
  [...voiceFiles.files].forEach((file) => form.append("voice", file, file.name));
  voiceImportStatus.textContent = tr("Importando e validando o pacote…");
  try {
    const result = await api("/api/voice/import", { method: "POST", body: form });
    voiceCapabilities = result.capabilities;
    voiceImportStatus.textContent = tr("Arquivos importados: {files}.", { files: result.saved.join(", ") });
    ttsProvider.value = "piper";
    currentTtsProvider = "piper";
    renderVoiceOptions();
    configDirty = true;
  } catch (error) {
    voiceImportStatus.textContent = tr("Falha na importação: {error}", { error: error.message });
  } finally {
    voiceFiles.value = "";
  }
});

previewVoiceBtn.addEventListener("click", async () => {
  previewVoiceBtn.disabled = true;
  iconButtonLabel(previewVoiceBtn, tr("Reproduzindo…"));
  try {
    await speakResponse(tr("Olá. Eu sou o Luck, seu assistente privado."));
  } finally {
    previewVoiceBtn.disabled = false;
    iconButtonLabel(previewVoiceBtn, tr("Ouvir prévia"));
  }
});

shutdownBtn.addEventListener("click", async () => {
  if (!window.confirm(tr("Encerrar o Luck agora?"))) return;
  try {
    await api("/api/shutdown", { method: "POST", body: "{}" });
    addNotice("Luck encerrando.");
  } catch (error) {
    addMessage("assistant", tr("Erro: {error}", { error: error.message }), "waiting");
  }
});

voiceBtn.addEventListener("click", () => {
  if (listening) stopListening(false);
  else startListening();
});
continuousVoice.addEventListener("change", () => {
  configDirty = true;
  if (continuousVoice.checked) {
    manualStop = false;
    startListening();
  } else {
    stopVoiceSession();
  }
});

window.speechSynthesis?.addEventListener?.("voiceschanged", () => renderVoiceOptions(ttsVoice.value));
setupBrowserRecognition();
updateConditionalFields();
Promise.all([loadStatus(true), loadVoiceCapabilities(), restoreChat()]).then(([status]) => {
  if (!status) {
    addNotice("Não consegui conectar ao Luck. Abra o Luck.bat para iniciar o servidor.", {}, "waiting");
  } else if (!conversation.childElementCount) {
    addNotice(currentRequireWakeWord
      ? "Luck ativo. Diga {wake} antes de comandos e mensagens."
      : "Luck ativo. A palavra-chave está desativada.", { wake: currentWakeWord });
  }
});

function startStatusPolling() {
  if (!statusTimer) statusTimer = window.setInterval(() => loadStatus(), 15000);
}
document.addEventListener("luck-language-change", () => {
  refreshChatPicker();
  setHistoryStatus(historyStatusKey);
  $("#requestStatus").textContent = composerBusy ? tr("Processando…") : "";
  const previousVoiceUi = voiceUi;
  if (!listening && !speaking && !voiceRequestInFlight) updateConditionalFields();
  updateVoiceUi(...previousVoiceUi);
  renderCapabilityOptions();
  renderVoiceOptions(ttsVoice.value);
  for (const message of conversation.querySelectorAll("[data-speaker]")) {
    message.setAttribute("aria-label", tr(message.dataset.speaker));
    if (message.dataset.noticeKey) {
      message.textContent = tr(message.dataset.noticeKey, JSON.parse(message.dataset.noticeParams));
    }
  }
  loadStatus();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    window.clearInterval(statusTimer);
    statusTimer = null;
  } else {
    loadStatus();
    startStatusPolling();
  }
});
startStatusPolling();

function stopVoiceSession() {
  voiceGeneration += 1;
  voiceSessionActive = false;
  window.clearTimeout(restartTimer);
  stopListening(true);
  cancelSpeech?.();
  if (speaking && currentTtsProvider !== "browser") {
    api("/api/voice/stop", { method: "POST", body: "{}" }).catch(() => {});
  }
  updateVoiceUi("Pausado", "Voz pausada. Clique em Falar para retomar.");
  setComposerBusy(composerBusy);
}
$("#stopVoiceBtn").addEventListener("click", stopVoiceSession);
window.addEventListener("pagehide", stopVoiceSession);
