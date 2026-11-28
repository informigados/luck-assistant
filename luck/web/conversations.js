/* Conversation snapshots stay in this browser profile, independent of AI sessions. */
const conversationDb = new Promise((resolve, reject) => {
  const request = indexedDB.open("luck.conversations", 1);
  request.onupgradeneeded = () => request.result.createObjectStore("chats", { keyPath: "id" });
  request.onsuccess = () => resolve(request.result);
  request.onerror = () => reject(request.error);
}).catch(() => null);

async function conversationTransaction(mode, operation) {
  const db = await conversationDb;
  if (!db) throw new Error("Conversation storage unavailable.");
  return new Promise((resolve, reject) => {
    const tx = db.transaction("chats", mode);
    const result = operation(tx.objectStore("chats"));
    tx.oncomplete = () => resolve(result?.result);
    tx.onabort = () => reject(tx.error || new Error(tr("A conversa mudou em outra janela ou o limite foi atingido.")));
  });
}

const conversationLibrary = {
  list: async () => (await conversationTransaction("readonly", store => store.getAll()))
    .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt)),
  save: (record, expectedRevision = 0) => conversationTransaction("readwrite", store => {
    const lookup = store.get(record.id);
    lookup.onsuccess = () => {
      const revision = lookup.result ? lookup.result.revision || 1 : 0;
      if (revision !== expectedRevision) { store.transaction.abort(); return; }
      const write = () => {
        record.revision = revision + 1;
        store.put(record);
      };
      if (revision) write();
      else {
        const count = store.count();
        count.onsuccess = () => {
          if (count.result >= maxStoredChats) store.transaction.abort();
          else write();
        };
      }
    };
  }),
  remove: (id) => conversationTransaction("readwrite", store => store.delete(id)),
  addAll: (records) => conversationTransaction("readwrite", store => {
    const count = store.count();
    count.onsuccess = () => {
      if (count.result + records.length > maxStoredChats) { store.transaction.abort(); return; }
      for (const record of records) {
        record.revision = 1;
        store.add(record);
      }
    };
  }),
  prune: (olderThan) => conversationTransaction("readwrite", store => {
    const cursor = store.openCursor();
    cursor.onsuccess = () => {
      const entry = cursor.result;
      if (!entry) return;
      if (entry.value.updatedAt < olderThan) entry.delete();
      entry.continue();
    };
  }),
};

const maxStoredChats = 40;
const maxBackupBytes = 32_000_000;

function boundedMessages(messages) {
  const encoder = new TextEncoder();
  let bytes = 0;
  const saved = [];
  for (const message of messages.slice(-200).reverse()) {
    const size = encoder.encode(JSON.stringify(message)).length;
    if (bytes + size > 600_000) break;
    saved.unshift(message);
    bytes += size;
  }
  return saved;
}

function importConversations(payload, defaultTitle) {
  const chats = payload?.version === 1 ? [{ title: defaultTitle, messages: payload.messages }]
    : payload?.version === 2 ? payload.conversations : null;
  if (!Array.isArray(chats) || !chats.length || chats.length > maxStoredChats) {
    throw new Error("Unsupported conversation backup.");
  }
  return chats.map((entry) => {
    if (!entry || typeof entry.title !== "string" || !Array.isArray(entry.messages) || entry.messages.length > 200) {
      throw new Error("Invalid conversation backup.");
    }
    const messages = entry.messages.map((message) => {
      if (!["user", "assistant"].includes(message?.role) || typeof message.text !== "string" || message.text.length > 20_000) {
        throw new Error("Invalid message in backup.");
      }
      return {
        role: message.role, text: message.text, time: typeof message.time === "string" ? message.time : "",
        sources: safeSources(message.sources),
      };
    });
    return {
      id: crypto.randomUUID(), title: entry.title.trim().slice(0, 100) || defaultTitle,
      updatedAt: new Date().toISOString(), messages: boundedMessages(messages),
    };
  });
}
