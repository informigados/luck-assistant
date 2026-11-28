const checkUpdateButton = $("#checkUpdate");
const installUpdateButton = $("#installUpdate");
const updateStatusElement = $("#updateStatus");
let updateStatusKey = "Verificando canal de atualização…";
let updateStatusArgs = {};
let availableUpdate = null;
let updatesEnabled = false;

function setUpdateStatus(key, args = {}) {
  updateStatusKey = key;
  updateStatusArgs = args;
  updateStatusElement.textContent = tr(key, args);
}

function renderUpdateAvailability(result, checked = false) {
  updatesEnabled = result.enabled;
  availableUpdate = result.version || null;
  checkUpdateButton.disabled = !updatesEnabled;
  installUpdateButton.hidden = !availableUpdate;
  if (!updatesEnabled) {
    setUpdateStatus("Versão {current}. O canal GitHub ainda não está configurado nesta instalação.", { current: result.current_version });
  } else if (availableUpdate) {
    setUpdateStatus("A versão {version} está disponível.", { version: availableUpdate });
  } else {
    setUpdateStatus(checked ? "Versão {current}. Nenhuma atualização disponível." : "Versão {current} instalada.",
      { current: result.current_version });
  }
}

function showUpdateError(error) {
  setUpdateStatus("Falha ao verificar ou instalar a atualização: {error}", { error: error.message });
}

checkUpdateButton.addEventListener("click", async () => {
  checkUpdateButton.disabled = true;
  installUpdateButton.hidden = true;
  setUpdateStatus("Buscando no GitHub…");
  try {
    renderUpdateAvailability(await api("/api/update/check", { method: "POST", body: "{}" }), true);
  } catch (error) {
    showUpdateError(error);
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

document.addEventListener("luck-language-change", () => setUpdateStatus(updateStatusKey, updateStatusArgs));
api("/api/update/status").then((result) => {
  renderUpdateAvailability(result);
  const checkedAt = Number(readPreference("luck.lastUpdateCheck") || 0);
  if (updatesEnabled && Date.now() - checkedAt > 86400000) {
    try { localStorage.setItem("luck.lastUpdateCheck", String(Date.now())); } catch {}
    checkUpdateButton.click();
  }
}).catch(showUpdateError);
