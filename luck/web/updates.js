const checkUpdateButton = $("#checkUpdate");
const installUpdateButton = $("#installUpdate");
const updateStatusElement = $("#updateStatus");
const updateCacheKey = "luck.updateResult";
const updateAttemptKey = "luck.lastUpdateCheck";
let updateStatusKey = "Verificando canal de atualização…";
let updateStatusArgs = {};
let availableUpdate = null;
let updatesEnabled = false;
let lastUpdateCheck = 0;
let repository = null;

function setUpdateStatus(key, args = {}) {
  updateStatusKey = key;
  updateStatusArgs = args;
  updateStatusElement.textContent = tr(key, args);
}

function renderUpdateDetails() {
  $("#updateChannel").textContent = updatesEnabled ? tr("Estável (GitHub Releases)") : tr("Indisponível");
  const date = $("#updateCheckedAt");
  date.textContent = lastUpdateCheck ? new Intl.DateTimeFormat(locale, {
    dateStyle: "short", timeStyle: "short",
  }).format(lastUpdateCheck) : "—";
}

function showUpdateResult(result, checkedAt) {
  availableUpdate = result.version;
  lastUpdateCheck = checkedAt;
  $("#latestUpdateVersion").textContent = result.latest_version;
  installUpdateButton.hidden = !availableUpdate;
  renderUpdateDetails();
  if (availableUpdate) setUpdateStatus("A versão {version} está disponível.", { version: availableUpdate });
  else setUpdateStatus("Nenhuma atualização disponível.");
}

function showUpdateError(error) {
  setUpdateStatus("Falha ao verificar ou instalar a atualização: {error}", { error: error.message });
}

checkUpdateButton.addEventListener("click", async () => {
  checkUpdateButton.disabled = true;
  installUpdateButton.hidden = true;
  setUpdateStatus("Buscando no GitHub…");
  try { localStorage.setItem(updateAttemptKey, String(Date.now())); } catch {}
  try {
    const result = await api("/api/update/check", { method: "POST", body: "{}" });
    if (result.repository !== repository || !result.latest_version) {
      throw new Error(tr("O canal de atualização mudou. Reabra o Luck e tente novamente."));
    }
    const checkedAt = Date.now();
    showUpdateResult(result, checkedAt);
    try { localStorage.setItem(updateCacheKey, JSON.stringify({ result, checkedAt })); } catch {}
  } catch (error) {
    showUpdateError(error);
  } finally {
    checkUpdateButton.disabled = !updatesEnabled;
  }
});

installUpdateButton.addEventListener("click", async () => {
  if (!availableUpdate || !window.confirm(tr("Baixar a versão {version} e abrir o instalador do Windows?", { version: availableUpdate }))) return;
  checkUpdateButton.disabled = true;
  installUpdateButton.disabled = true;
  setUpdateStatus("Baixando e verificando o instalador…");
  try {
    await api("/api/update/install", { method: "POST", body: JSON.stringify({ version: availableUpdate }) });
    installUpdateButton.hidden = true;
    setUpdateStatus("Instalador aberto. Siga as instruções do Windows para concluir.");
  } catch (error) {
    showUpdateError(error);
  } finally {
    checkUpdateButton.disabled = false;
    installUpdateButton.disabled = false;
  }
});

document.addEventListener("luck-language-change", () => {
  renderUpdateDetails();
  setUpdateStatus(updateStatusKey, updateStatusArgs);
});
api("/api/update/status").then((result) => {
  repository = result.repository;
  updatesEnabled = result.enabled;
  $("#aboutVersion").textContent = result.current_version;
  renderUpdateDetails();
  if (!updatesEnabled) {
    setUpdateStatus("O canal GitHub ainda não está configurado nesta instalação.");
    return;
  }
  checkUpdateButton.disabled = false;
  setUpdateStatus("Aguardando a primeira verificação.");
  let cached;
  try { cached = JSON.parse(readPreference(updateCacheKey)); } catch {}
  const now = Date.now();
  if (cached?.result?.repository === repository && cached.result.current_version === result.current_version
      && cached.result.latest_version && Number.isFinite(cached.checkedAt)
      && cached.checkedAt > 0 && cached.checkedAt <= now) {
    showUpdateResult(cached.result, cached.checkedAt);
  }
  const attemptedAt = Number(readPreference(updateAttemptKey) || 0);
  if (!(now - attemptedAt >= 0 && now - attemptedAt < 86400000)) checkUpdateButton.click();
}).catch(showUpdateError);
