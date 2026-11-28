const setupGuide = $("#setupGuide");
const setupPreference = "luck.setupGuide";
setupGuide.open = readPreference(setupPreference) !== "closed";
setupGuide.addEventListener("toggle", () => {
  try { localStorage.setItem(setupPreference, setupGuide.open ? "open" : "closed"); } catch {}
});
setupGuide.querySelectorAll("[data-setup-target]").forEach((button) => {
  button.addEventListener("click", () => document.getElementById(button.dataset.setupTarget).focus());
});

const onlineTestButton = $("#testOnlineAi");
const onlineTestStatus = $("#onlineAiTestStatus");
const onlineTestMessages = {
  ready: "O provedor confirmou acesso ao modelo configurado.",
  missing_key: "Defina a variável de ambiente da chave e reabra o Luck.",
  rejected: "O provedor recusou o acesso. Confira a chave e as permissões.",
  model_missing: "O provedor respondeu, mas o modelo configurado não apareceu na lista.",
  unsupported: "Este provedor não disponibilizou a lista de modelos para o teste.",
  unavailable: "Não foi possível concluir o teste. Confira o endereço e a conexão.",
};
let onlineTestMessage = "";
let onlineTestRequest = null;

function renderOnlineTest(message = onlineTestMessage) {
  onlineTestMessage = message;
  onlineTestStatus.textContent = message ? tr(message) : "";
}

onlineTestButton.addEventListener("click", async () => {
  if (configDirty) {
    renderOnlineTest("Salve as configurações para testar o endereço atual.");
    return;
  }
  const request = new AbortController();
  onlineTestRequest = request;
  onlineTestButton.disabled = true;
  renderOnlineTest("Verificando acesso ao provedor…");
  try {
    const result = await api("/api/ai/online/test", {
      method: "POST", body: "{}", signal: AbortSignal.any([request.signal, AbortSignal.timeout(25000)]),
    });
    if (!request.signal.aborted) renderOnlineTest(onlineTestMessages[result.status] || onlineTestMessages.unavailable);
  } catch {
    if (!request.signal.aborted) renderOnlineTest(onlineTestMessages.unavailable);
  } finally {
    onlineTestRequest = null;
    onlineTestButton.disabled = false;
  }
});

for (const field of [aiMode, $("#onlineAiUrl"), $("#onlineAiModel"), $("#onlineAiKeyEnv")]) {
  field.addEventListener("input", () => {
    onlineTestRequest?.abort();
    renderOnlineTest("");
  });
}
document.addEventListener("luck-language-change", () => renderOnlineTest());
