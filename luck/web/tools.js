function toolRequest(path, data) {
  return api(path, { method: "POST", body: JSON.stringify(data) });
}

function toolForm(form, status, action) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector("button[type=submit]");
    button.disabled = true;
    status.textContent = tr("Processando…");
    try {
      await action(Object.fromEntries(new FormData(form)));
    } catch (error) {
      status.textContent = tr("Erro: {error}", { error: error.message });
    } finally {
      button.disabled = false;
    }
  });
}

const webForm = $("#webSearchForm");
const webStatus = $("#webSearchStatus");
webForm.elements.provider.addEventListener("change", () => {
  const wikipedia = webForm.elements.provider.value === "wikipedia";
  if (wikipedia) webForm.elements.period.value = "";
  webForm.elements.period.disabled = wikipedia;
});
toolForm(webForm, webStatus, async (values) => {
  const list = $("#webSearchResults");
  list.replaceChildren();
  const data = await toolRequest("/api/search/web", { ...values, locale, period: values.period || null });
  for (const source of data.results) {
    const [safe] = safeSources([source]);
    if (!safe) continue;
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = safe.url;
    link.textContent = `${safe.title || safe.url} · ${safe.provider}`;
    link.rel = "noopener noreferrer";
    link.target = "_blank";
    const snippet = document.createElement("p");
    snippet.textContent = source.snippet;
    item.append(link, snippet);
    list.append(item);
  }
  const names = data.providers.map(item => `${item.name} · ${tr({
    ok: "Com resultados", empty: "Sem resultados", unavailable: "Indisponível",
  }[item.status])}`).join(" / ");
  webStatus.textContent = names;
});

const fileStatus = $("#fileSearchStatus");
toolForm($("#fileSearchForm"), fileStatus, async (values) => {
  const list = $("#fileSearchResults");
  list.replaceChildren();
  const data = await toolRequest("/api/search/files", values);
  for (const result of data.results) {
    const item = document.createElement("li");
    item.textContent = result.path;
    list.append(item);
  }
  fileStatus.textContent = tr(data.truncated ? "A busca atingiu um limite. Restrinja os filtros."
    : data.results.length ? "Busca concluída." : "Sem resultados");
});

const remindersForm = $("#reminderForm");
const reminderStatus = $("#reminderStatus");
const reminderNotifications = $("#reminderNotifications");
let reminders = [];
let reminderQueue = Promise.resolve();
let pollingReminders = false;
let reminderView = "";

function renderReminders(force = false) {
  const list = $("#reminderList");
  const now = Date.now();
  const due = reminders.filter(item => !item.completed && Date.parse(item.due_at) <= now).length;
  const view = JSON.stringify([reminders, due, locale]);
  if (!force && view === reminderView) return;
  reminderView = view;
  const count = $("#dueCount");
  count.textContent = due;
  count.hidden = !due;
  count.title = tr("Lembretes vencidos");
  list.replaceChildren();
  for (const item of reminders) {
    const row = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = item.title;
    const when = document.createElement("p");
    when.textContent = new Date(item.due_at).toLocaleString(locale) +
      (item.completed ? ` · ${tr("Concluído")}` : Date.parse(item.due_at) <= now ? ` · ${tr("Vencido")}` : "");
    row.append(title, when);
    const actions = document.createElement("div");
    actions.className = "chat-actions";
    for (const [action, label, icon] of [["complete", "Concluir", "check"], ["delete", "Excluir", "trash"]]) {
      if (action === "complete" && item.completed) continue;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "icon-button";
      const graphic = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      graphic.setAttribute("class", "icon");
      graphic.setAttribute("aria-hidden", "true");
      const shape = document.createElementNS("http://www.w3.org/2000/svg", "use");
      shape.setAttribute("href", `#i-${icon}`);
      graphic.append(shape);
      btn.append(graphic, tr(label));
      btn.addEventListener("click", async () => {
        if (action === "delete" && !window.confirm(tr("Excluir este lembrete?"))) return;
        btn.disabled = true;
        try { await updateReminderList({ action, id: item.id }); }
        catch (error) {
          reminderStatus.textContent = tr("Erro: {error}", { error: error.message });
          btn.disabled = false;
        }
      });
      actions.append(btn);
    }
    row.append(actions);
    list.append(row);
  }
}

function updateReminderList(payload) {
  reminderQueue = reminderQueue.catch(() => {}).then(async () => {
    const data = await toolRequest("/api/reminders", payload);
    reminders = data.reminders;
    reminderNotifications.checked = data.notifications === true;
    reminderNotifications.disabled = false;
    renderReminders();
  });
  return reminderQueue;
}

reminderNotifications.addEventListener("change", async () => {
  const enabled = reminderNotifications.checked;
  reminderNotifications.disabled = true;
  try { await updateReminderList({ action: "notifications", enabled }); }
  catch (error) {
    reminderNotifications.checked = !enabled;
    reminderNotifications.disabled = false;
    reminderStatus.textContent = tr("Erro: {error}", { error: error.message });
  }
});

toolForm(remindersForm, reminderStatus, async (values) => {
  const due = new Date(values.due);
  await updateReminderList({ action: "create", title: values.title, due_at: due.toISOString() });
  remindersForm.reset();
  reminderStatus.textContent = tr("Lembrete criado.");
});

function refreshDueReminders() {
  if (document.hidden || pollingReminders) return;
  renderReminders();
  pollingReminders = true;
  updateReminderList({ action: "list" }).catch(() => {}).finally(() => { pollingReminders = false; });
}
refreshDueReminders();
window.setInterval(refreshDueReminders, 15_000);
document.addEventListener("visibilitychange", refreshDueReminders);
document.addEventListener("luck-language-change", () => renderReminders(true));
