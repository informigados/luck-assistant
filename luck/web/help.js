const helpTopics = [
  [
    ["Começar", "Getting started", "Primeros pasos"],
    ["Digite uma mensagem na conversa ou escolha um comando rápido. Se a palavra-chave estiver ativada, comece com “Luck,”. O modo sem IA permite usar comandos locais.",
     "Type a message or choose a quick command. If the wake word is enabled, start with “Luck,”. AI-off mode keeps local commands available.",
     "Escribe en el chat o elige un comando rápido. Si está activa la palabra de activación, empieza con «Luck,». El modo sin IA permite usar comandos locales."],
  ],
  [
    ["Configurar IA", "Set up AI", "Configurar la IA"],
    ["Em Preferências, selecione Ollama para conversa local. Instale o Ollama, baixe um modelo e use o teste de conexão para conferir a lista de modelos. Para IA online, configure o endpoint, o modelo e a variável de ambiente da chave antes de abrir o app. Escolha o tamanho das respostas no mesmo painel.",
     "Choose Ollama in Preferences for local chat. Install Ollama, download a model, and use the connection test to list models. For online AI, set the endpoint, model, and API-key environment variable before starting Luck. Choose the reply length in the same panel.",
     "Selecciona Ollama en Preferencias para conversar localmente. Instala Ollama, descarga un modelo y usa la prueba de conexión para ver los modelos. Para la IA en línea, configura el endpoint, el modelo y la variable de la clave antes de abrir Luck. Ajusta la longitud de la respuesta en el mismo panel."],
  ],
  [
    ["Conversas e backup", "Conversations and backup", "Conversaciones y respaldo"],
    ["Em Opções da conversa, ative o salvamento para guardar conversas neste perfil. Use Renomear, Importar e Backup de todas para organizar e transferir o histórico. Retomar contexto autoriza o uso de até 12 mensagens recentes pela IA. Você pode cancelar ou reenviar uma resposta interrompida.",
     "Use Conversation options to save in this profile. Rename, Import, and Back up all let you organize or move history. Resume context lets AI use up to 12 recent messages. You can cancel or retry an interrupted reply.",
     "Usa Opciones de conversación para guardar en este perfil. Renombrar, Importar y Respaldar todas permiten organizar o mover el historial. Retomar el contexto permite usar hasta 12 mensajes recientes. Puedes cancelar o reintentar una respuesta interrumpida."],
  ],
  [
    ["Falar e ouvir", "Speak and listen", "Hablar y escuchar"],
    ["Em Preferências, escolha o reconhecimento e a síntese de voz. Clique em Falar e permita o microfone. No modo Whisper, prepare o modelo antes de gravar. A edição Windows com voz offline inclui o motor. Modelos são baixados separadamente.",
     "Choose speech recognition and synthesis in Preferences. Click Talk and allow microphone access. In Whisper mode, prepare a model before recording. The Windows offline voice edition includes the runtime. Models are downloaded separately.",
     "Elige el reconocimiento y la síntesis en Preferencias. Haz clic en Hablar y permite el micrófono. En modo Whisper, prepara un modelo antes de grabar. La edición de Windows con voz sin conexión incluye el motor. Los modelos se descargan por separado."],
  ],
  [
    ["Pesquisar", "Search", "Buscar"],
    ["Abra Ferramentas para pesquisar na web por provedor e período. Use a busca local para localizar por nome ou conteúdo de texto dentro da pasta configurada. A busca local não envia o conteúdo dos arquivos ao provedor de IA.",
     "Open Tools to search the web by provider and date. Use local search to find files by name or text in the configured folder. Local search does not send file contents to an AI provider.",
     "Abre Herramientas para buscar en la web por proveedor y fecha. Busca archivos por nombre o texto en la carpeta configurada. La búsqueda local no envía el contenido al proveedor de IA."],
  ],
  [
    ["Lembretes e bandeja", "Reminders and tray", "Recordatorios y bandeja"],
    ["Crie, conclua e exclua lembretes em Ferramentas. No Windows, ative notificações e mantenha o modo bandeja aberto para receber avisos do sistema. Use Ctrl+Alt+L para abrir a janela quando o atalho estiver disponível.",
     "Create, complete, and delete reminders in Tools. On Windows, enable notifications and keep tray mode running to receive system alerts. Use Ctrl+Alt+L to open the window when the shortcut is available.",
     "Crea, completa y elimina recordatorios en Herramientas. En Windows, activa las notificaciones y mantén el modo bandeja abierto para recibir avisos. Usa Ctrl+Alt+L para abrir la ventana si la combinación está disponible."],
  ],
  [
    ["Privacidade e atualizações", "Privacy and updates", "Privacidad y actualizaciones"],
    ["O serviço do Luck roda neste computador. Ollama local e Whisper processam os dados aqui. IA online, busca web e alguns serviços de voz usam a internet. Abra Sobre para consultar a versão do Luck e buscar atualizações.",
     "Luck runs on this computer. Local Ollama and Whisper process data here. Online AI, web search, and some speech services use the internet. Open About to see your version and check for updates.",
     "Luck funciona en este equipo. Ollama local y Whisper procesan los datos aquí. La IA en línea, la búsqueda web y algunos servicios de voz usan internet. Abre Acerca de para consultar la versión y buscar actualizaciones."],
  ],
];

function renderHelp() {
  const index = locale === "en" ? 1 : locale === "es" ? 2 : 0;
  const list = $("#helpTopics");
  const expanded = [...list.children].map((item) => item.open);
  list.replaceChildren(...helpTopics.map(([title, content], position) => {
    const section = document.createElement("details");
    section.open = expanded[position] ?? position === 0;
    const heading = document.createElement("summary");
    heading.textContent = title[index];
    const text = document.createElement("p");
    text.textContent = content[index];
    section.append(heading, text);
    return section;
  }));
}

renderHelp();
document.addEventListener("luck-language-change", renderHelp);
