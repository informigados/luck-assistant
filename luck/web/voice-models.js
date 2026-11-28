const modelPanel = $("#whisperTools");
const modelStatus = $("#whisperModelStatus");
const prepareWhisperButton = $("#prepareWhisper");
const removeWhisperButton = $("#removeWhisper");
let modelSnapshot = null;
let modelRequest = null;
let modelTimer = null;

function modelSize(size) {
  const unit = size >= 1e9 ? "GB" : "MB";
  return `${new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(size / (unit === "GB" ? 1e9 : 1e6))} ${unit}`;
}

function modelAction(action, model) {
  return api("/api/voice/models", { method: "POST", body: JSON.stringify({ action, model }) });
}

function renderWhisperModels() {
  const selected = modelSnapshot?.models.find((item) => item.name === $("#sttModel").value);
  const active = modelSnapshot?.models.some((item) => item.state === "preparing");
  prepareWhisperButton.disabled = Boolean(modelRequest || !modelSnapshot?.available || active ||
    !selected || ["ready", "blocked", "incomplete"].includes(selected.state));
  removeWhisperButton.hidden = !modelSnapshot?.available || !["ready", "incomplete"].includes(selected?.state);
  removeWhisperButton.disabled = Boolean(modelRequest);
  if (!modelSnapshot) return;
  const labels = {
    not_prepared: "Baixe o modelo da Systran no Hugging Face ({size}).",
    ready: "Modelo pronto para reconhecimento offline.",
    preparing: "Baixando e verificando o modelo…",
    failed: "Falha na preparação. Confira a conexão e o espaço em disco.",
    blocked: "O diretório do modelo está bloqueado.",
    incomplete: "Modelo incompleto. Remova-o antes de baixar novamente.",
  };
  const key = !modelSnapshot.available ? "Use a edição Windows com voz offline ou instale o extra Python de voz."
    : active && selected?.state !== "preparing" ? "Outro modelo está sendo preparado."
    : labels[selected?.state];
  modelStatus.textContent = key ? tr(key, { size: selected ? modelSize(selected.size) : "" }) : "";
  clearTimeout(modelTimer);
  if (active && !modelPanel.hidden && !modelRequest) modelTimer = setTimeout(refreshWhisperModels, 2500);
}

function refreshWhisperModels(action = "status", model = null) {
  if (modelPanel.hidden || modelRequest) return;
  modelRequest = modelAction(action, model);
  renderWhisperModels();
  modelRequest.then((result) => {
    modelSnapshot = result;
    modelRequest = null;
    renderWhisperModels();
  }, (error) => {
    modelRequest = null;
    renderWhisperModels();
    modelStatus.textContent = tr("Erro: {error}", { error: error.message });
  });
}

prepareWhisperButton.addEventListener("click", () => {
  const selected = modelSnapshot.models.find((item) => item.name === $("#sttModel").value);
  if (selected && window.confirm(tr("Baixar e verificar o modelo {model} ({size})?",
    { model: selected.name, size: modelSize(selected.size) }))) refreshWhisperModels("prepare", selected.name);
});
removeWhisperButton.addEventListener("click", () => {
  const model = $("#sttModel").value;
  if (window.confirm(tr("Remover o modelo {model} deste perfil?", { model }))) refreshWhisperModels("remove", model);
});
document.addEventListener("luck-whisper-settings-change", () => {
  renderWhisperModels();
  if (!modelSnapshot) refreshWhisperModels();
});
document.addEventListener("luck-language-change", renderWhisperModels);
refreshWhisperModels();
