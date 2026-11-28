const catalog = {
  "Retomar contexto": ["Resume context", "Retomar el contexto"],
  "Cancelar resposta": ["Cancel reply", "Cancelar respuesta"],
  "Resposta cancelada.": ["Reply canceled.", "Respuesta cancelada."],
  "A conversa foi retomada. A IA usará as mensagens recentes nas próximas respostas.": ["Conversation resumed. AI will use recent messages in its next replies.", "Conversación retomada. La IA usará los mensajes recientes en sus próximas respuestas."],
  "Usar as mensagens recentes do histórico como contexto da IA?": ["Use recent chat history as AI context?", "¿Usar los mensajes recientes del historial como contexto de IA?"],
  "Testar conexão com Ollama": ["Test Ollama connection", "Probar conexión con Ollama"],
  "Salve as configurações para testar o endereço atual.": ["Save settings to test the current address.", "Guarda los ajustes para probar la dirección actual."],
  "Verificando conexão com Ollama…": ["Checking Ollama connection…", "Comprobando la conexión con Ollama…"],
  "Não consegui conectar ao Ollama. Abra o Ollama ou confira o endereço.": ["Could not connect to Ollama. Start it or check the address.", "No se pudo conectar a Ollama. Inícialo o comprueba la dirección."],
  "O Ollama respondeu, mas ainda precisa de um modelo.": ["Ollama responded and needs a model. Try ollama pull llama3.2:3b.", "Ollama respondió y necesita un modelo. Prueba ollama pull llama3.2:3b."],
  "Ollama conectado. Selecione um dos modelos disponíveis ou use auto.": ["Ollama is connected. Pick an installed model or use auto.", "Ollama está conectado. Elige un modelo instalado o usa auto."],
  "Tamanho da resposta": ["Reply length", "Longitud de la respuesta"],
  "Adaptável": ["Adaptive", "Adaptable"],
  "Curta": ["Short", "Corta"],
  "Média": ["Medium", "Media"],
  "Detalhada": ["Detailed", "Detallada"],
  "Você também pode pedir mais ou menos detalhes na mensagem.": ["You can also request more or less detail in your message.", "También puedes pedir más o menos detalle en tu mensaje."],
  "Atualizações": ["Updates", "Actualizaciones"],
  "Verificando canal de atualização…": ["Checking update channel…", "Comprobando el canal de actualizaciones…"],
  "Buscar atualizações": ["Check for updates", "Buscar actualizaciones"],
  "Baixar e instalar": ["Download and install", "Descargar e instalar"],
  "Versão {current}. O canal GitHub ainda não está configurado nesta instalação.": ["Version {current}. This installation has no GitHub update channel.", "Versión {current}. Esta instalación no tiene un canal de actualizaciones de GitHub."],
  "Versão {current} instalada.": ["Version {current} installed.", "Versión {current} instalada."],
  "Versão {current}. Nenhuma atualização disponível.": ["Version {current}. You're up to date.", "Versión {current}. No hay actualizaciones disponibles."],
  "A versão {version} está disponível.": ["Version {version} is available.", "La versión {version} está disponible."],
  "Buscando no GitHub…": ["Checking GitHub…", "Buscando en GitHub…"],
  "Baixando e verificando o instalador…": ["Downloading and verifying the installer…", "Descargando y verificando el instalador…"],
  "Instalador aberto. Siga as instruções do Windows para concluir.": ["Installer opened. Follow the Windows prompts to finish.", "Instalador abierto. Sigue las instrucciones de Windows."],
  "Baixar a versão {version} e abrir o instalador do Windows?": ["Download version {version} and open the Windows installer?", "¿Descargar la versión {version} y abrir el instalador de Windows?"],
  "Falha ao verificar ou instalar a atualização: {error}": ["Could not check or install the update: {error}", "No se pudo comprobar o instalar la actualización: {error}"],
  "Ir para a conversa": ["Skip to conversation", "Ir a la conversación"],
  "Assistente pessoal": ["Personal assistant", "Asistente personal"],
  "Carregando": ["Loading", "Cargando"],
  "Palavra-chave": ["Wake word", "Palabra de activación"],
  "Ativação": ["Activation", "Activación"],
  "Obrigatória": ["Required", "Obligatoria"],
  "Livre": ["Optional", "Opcional"],
  "Inteligência": ["AI", "Inteligencia"],
  "IA local": ["Local AI", "IA local"],
  "Voz": ["Voice", "Voz"],
  "Verificando": ["Checking", "Comprobando"],
  "Comandos rápidos": ["Quick commands", "Comandos rápidos"],
  "Hora": ["Time", "Hora"],
  "Downloads": ["Downloads", "Descargas"],
  "Pesquisar": ["Search", "Buscar"],
  "Voz do navegador e pesquisas podem usar a internet.": ["Browser voice and web searches may use the internet.", "La voz del navegador y las búsquedas web pueden usar Internet."],
  "Comandos e conversa": ["Commands and chat", "Comandos y conversación"],
  "Encerrar": ["Shut down", "Cerrar Luck"],
  "Guardar conversa neste navegador": ["Save chat in this browser", "Guardar conversación en este navegador"],
  "Consulte ou exporte o histórico salvo. Para reutilizá-lo com a IA, escolha Retomar contexto.": ["View or export saved chat. To use it with AI, choose Resume context.", "Consulta o exporta el historial guardado. Para usarlo con la IA, elige Retomar el contexto."],
  "Exportar": ["Export", "Exportar"],
  "Limpar conversa": ["Clear chat", "Borrar conversación"],
  "Conversa com o Luck": ["Chat with Luck", "Conversación con Luck"],
  "Verificando recursos de voz.": ["Checking voice features.", "Comprobando funciones de voz."],
  "Pausar voz": ["Pause voice", "Pausar voz"],
  "Pergunte ou peça uma ação ao Luck": ["Ask Luck a question or request an action", "Haz una pregunta o pide una acción a Luck"],
  "Mensagem para o Luck": ["Message for Luck", "Mensaje para Luck"],
  "Falar com o Luck": ["Talk to Luck", "Hablar con Luck"],
  "Falar": ["Talk", "Hablar"],
  "Enviar": ["Send", "Enviar"],
  "Preferências": ["Preferences", "Preferencias"],
  "Idioma da interface": ["Interface language", "Idioma de la interfaz"],
  "Painéis": ["Panels", "Paneles"],
  "Configurações": ["Settings", "Configuración"],
  "Eventos": ["Events", "Eventos"],
  "Modo de IA": ["AI mode", "Modo de IA"],
  "Local — recomendado": ["Local — recommended", "Local — recomendado"],
  "Online — compatível": ["Online — compatible", "En línea — compatible"],
  "Sem IA": ["AI off", "Sin IA"],
  "O processamento local preserva seus dados no computador.": ["Local processing keeps your data on this computer.", "El procesamiento local mantiene los datos en este equipo."],
  "URL do Ollama": ["Ollama URL", "URL de Ollama"],
  "Modelo local": ["Local model", "Modelo local"],
  "Endpoint compatível": ["Compatible endpoint", "Punto de conexión compatible"],
  "Modelo online": ["Online model", "Modelo en línea"],
  "Variável da chave": ["Key environment variable", "Variable de entorno de la clave"],
  "A chave fica em uma variável do Windows e nunca é salva pelo Luck.": ["Luck reads the key from an environment variable.", "Luck lee la clave de una variable de entorno."],
  "Síntese de voz": ["Speech synthesis", "Síntesis de voz"],
  "Navegador": ["Browser", "Navegador"],
  "Windows nativo": ["Native Windows", "Windows nativo"],
  "Piper offline": ["Piper offline", "Piper sin conexión"],
  "Voz de resposta": ["Reply voice", "Voz de respuesta"],
  "Automática": ["Automatic", "Automática"],
  "Velocidade": ["Speed", "Velocidad"],
  "Ouvir prévia": ["Play sample", "Escuchar muestra"],
  "Reconhecimento de fala": ["Speech recognition", "Reconocimiento de voz"],
  "Whisper offline": ["Whisper offline", "Whisper sin conexión"],
  "Modelo Whisper": ["Whisper model", "Modelo Whisper"],
  "Tiny — mais rápido": ["Tiny — fastest", "Tiny — más rápido"],
  "Small — recomendado": ["Small — recommended", "Small — recomendado"],
  "Large v3 — mais preciso": ["Large v3 — most accurate", "Large v3 — más preciso"],
  "Responder falando": ["Speak replies", "Leer respuestas en voz alta"],
  "Escuta contínua": ["Continuous listening", "Escucha continua"],
  "Importar voz Piper": ["Import Piper voice", "Importar voz de Piper"],
  "Envie o par seguro .onnx + .json. Executáveis não são aceitos.": ["Select the .onnx and .json voice files.", "Selecciona los archivos de voz .onnx y .json."],
  "Ativação e sistema": ["Activation and system", "Activación y sistema"],
  "Exigir palavra-chave": ["Require wake word", "Exigir palabra de activación"],
  "Variações reconhecidas": ["Recognized alternatives", "Variantes reconocidas"],
  "Pasta de busca local": ["Local search folder", "Carpeta de búsqueda local"],
  "Máximo de resultados": ["Maximum results", "Máximo de resultados"],
  "Salvar configurações": ["Save settings", "Guardar configuración"],
  "Eventos recentes": ["Recent events", "Eventos recientes"],
  "Nenhuma atividade registrada nesta sessão.": ["No activity in this session.", "No hay actividad en esta sesión."],
  "Você": ["You", "Tú"],
  "Indisponível": ["Unavailable", "No disponible"],
  "Ativo": ["Active", "Activo"],
  "Parado": ["Stopped", "Detenido"],
  "Erro": ["Error", "Error"],
  "Ouvindo": ["Listening", "Escuchando"],
  "Pronto": ["Ready", "Listo"],
  "Processando": ["Processing", "Procesando"],
  "Processando…": ["Processing…", "Procesando…"],
  "Pausado": ["Paused", "En pausa"],
  "Reproduzindo…": ["Playing…", "Reproduciendo…"],
  "Preparando sua resposta…": ["Preparing your reply…", "Preparando tu respuesta…"],
  "Clique em Falar e diga qualquer comando.": ["Select Talk and say a command.", "Selecciona Hablar y di un comando."],
  "Clique em Falar e diga: {wake} status.": ["Select Talk and say: {wake} status.", "Selecciona Hablar y di: {wake} status."],
  "Diga uma frase com {wake}.": ["Say a phrase with {wake}.", "Di una frase con {wake}."],
  "Diga seu comando.": ["Say your command.", "Di tu comando."],
  "Nenhuma voz disponível": ["No voice available", "No hay voces disponibles"],
  "{voice} · seleção salva": ["{voice} · saved selection", "{voice} · selección guardada"],
  "Quando o Ollama roda neste computador, a conversa por IA fica local.": ["When Ollama runs on this computer, AI chat stays local.", "Cuando Ollama se ejecuta en este equipo, la conversación con IA se mantiene local."],
  "As mensagens serão enviadas ao provedor configurado.": ["Messages are sent to the configured provider.", "Los mensajes se envían al proveedor configurado."],
  "Somente comandos locais reconhecidos ficam disponíveis.": ["Only recognized local commands are available.", "Solo están disponibles los comandos locales reconocidos."],
  "Whisper offline — instalar": ["Whisper offline — installation required", "Whisper sin conexión — requiere instalación"],
  "Piper offline — configurar": ["Piper offline — setup required", "Piper sin conexión — requiere configuración"],
  "Servidor indisponível. Tentando reconectar.": ["Server unavailable. Trying to reconnect.", "Servidor no disponible. Intentando reconectar."],
  "Configurações salvas.": ["Settings saved.", "Configuración guardada."],
  "Erro ao salvar: {error}": ["Could not save: {error}", "No se pudo guardar: {error}"],
  "Encerrar o Luck agora?": ["Shut down Luck now?", "¿Cerrar Luck ahora?"],
  "Luck encerrando.": ["Luck is shutting down.", "Luck se está cerrando."],
  "Luck ativo. Diga {wake} antes de comandos e mensagens.": ["Luck is active. Say {wake} before commands and messages.", "Luck está activo. Di {wake} antes de enviar comandos y mensajes."],
  "Luck ativo. A palavra-chave está desativada.": ["Luck is active. The wake word is disabled.", "Luck está activo. La palabra de activación está deshabilitada."],
  "Não consegui conectar ao Luck. Abra o Luck.bat para iniciar o servidor.": ["Could not connect to Luck. Run Luck.bat to start the server.", "No se pudo conectar con Luck. Ejecuta Luck.bat para iniciar el servidor."],
  "Limpar a conversa e apagar a cópia deste navegador?": ["Clear the chat and delete this browser’s copy?", "¿Borrar la conversación y la copia de este navegador?"],
  "Conversa limpa.": ["Chat cleared.", "Conversación borrada."],
  "A conversa local foi limpa. O servidor não confirmou a limpeza do contexto anterior.": ["The local chat was cleared. The server did not confirm that the previous context was cleared.", "Se borró la conversación local. El servidor no confirmó que se haya borrado el contexto anterior."],
  "O servidor não confirmou a limpeza do contexto anterior.": ["The server did not confirm that the previous context was cleared.", "El servidor no confirmó que se haya borrado el contexto anterior."],
  "O navegador não conseguiu acessar o histórico local.": ["The browser could not access local chat history.", "El navegador no pudo acceder al historial local."],
  "Falha HTTP {status}": ["HTTP error {status}", "Error HTTP {status}"],
  "Erro: {error}": ["Error: {error}", "Error: {error}"],
  "A conexão foi interrompida antes de concluir a resposta.": ["The connection ended before the reply was complete.", "La conexión se interrumpió antes de completar la respuesta."],
  "Olá. Eu sou o Luck, seu assistente privado.": ["Hello. I’m Luck, your personal assistant.", "Hola. Soy Luck, tu asistente personal."],
  "Voz pausada. Clique em Falar para retomar.": ["Voice paused. Select Talk to resume.", "Voz en pausa. Selecciona Hablar para continuar."],
  "Microfone ativado. Pode falar agora.": ["Microphone active. You can talk now.", "Micrófono activo. Ya puedes hablar."],
  "Permita o microfone no navegador.": ["Allow microphone access in the browser.", "Permite el acceso al micrófono en el navegador."],
  "Não ouvi fala suficiente.": ["I didn’t hear enough speech.", "No escuché suficiente voz."],
  "Não encontrei um microfone ativo.": ["No active microphone found.", "No se encontró ningún micrófono activo."],
  "Serviço de voz do navegador indisponível. Tente o Chrome ou selecione Whisper offline nas configurações.": ["Browser speech service unavailable. Try Chrome or select offline Whisper in settings.", "Servicio de voz del navegador no disponible. Prueba Chrome o selecciona Whisper sin conexión en la configuración."],
  "Respondendo": ["Speaking", "Respondiendo"],
  "Luck está falando. O microfone está pausado para evitar eco.": ["Luck is speaking. The microphone is paused to avoid echo.", "Luck está hablando. El micrófono está en pausa para evitar el eco."],
  "Não consegui reproduzir a voz: {error}": ["Could not play speech: {error}", "No se pudo reproducir la voz: {error}"],
  "Erro de voz: {error}": ["Voice error: {error}", "Error de voz: {error}"],
  "Aguardando": ["Waiting", "En espera"],
  "Aguardando permissão do microfone.": ["Waiting for microphone permission.", "Esperando permiso para usar el micrófono."],
  "Não encontrei um microfone disponível.": ["No microphone available.", "No se encontró un micrófono disponible."],
  "Ouvindo offline": ["Listening offline", "Escuchando sin conexión"],
  "Fale normalmente; o envio ocorre após uma breve pausa.": ["Speak normally. Your message is sent after a brief pause.", "Habla normalmente. Tu mensaje se envía tras una breve pausa."],
  "Transcrevendo": ["Transcribing", "Transcribiendo"],
  "Processando a fala localmente com Whisper.": ["Transcribing speech locally with Whisper.", "Transcribiendo la voz localmente con Whisper."],
  "Não consegui reconhecer uma frase.": ["Could not recognize a phrase.", "No se pudo reconocer una frase."],
  "Não consegui verificar as vozes: {error}": ["Could not check available voices: {error}", "No se pudieron comprobar las voces: {error}"],
  "Importando e validando o pacote…": ["Importing and checking the files…", "Importando y comprobando los archivos…"],
  "Arquivos importados: {files}.": ["Imported files: {files}.", "Archivos importados: {files}."],
  "Falha na importação: {error}": ["Import failed: {error}", "Error de importación: {error}"],
};

function readPreference(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}

const languageSelect = document.querySelector("#languageSelect");
const localeKey = "luck.interfaceLanguage";
const savedLocale = readPreference(localeKey);
let locale = ["en", "pt-BR", "es"].includes(savedLocale) ? savedLocale : "en";

function tr(key, params = {}) {
  const translation = catalog[key]?.[locale === "en" ? 0 : locale === "es" ? 1 : -1] || key;
  return translation.replace(/\{(\w+)\}/g, (token, name) => params[name] ?? token);
}

// Capture the default Portuguese markup once, including labels with nested controls.
const originalUi = [];
for (const element of document.querySelectorAll(".app-shell *, .skip-link")) {
  if (element.closest("svg, #languageSelect")) continue;
  for (const node of element.childNodes) {
    const label = node.nodeType === Node.TEXT_NODE && node.data.trim();
    if (label && Object.hasOwn(catalog, label)) originalUi.push(() => { node.data = tr(label); });
  }
  for (const attribute of ["aria-label", "placeholder", "title"]) {
    const label = element.getAttribute(attribute);
    if (label && Object.hasOwn(catalog, label)) originalUi.push(() => { element.setAttribute(attribute, tr(label)); });
  }
}

function applyLanguage() {
  document.documentElement.lang = locale;
  languageSelect.value = locale;
  originalUi.forEach((translate) => translate());
}

applyLanguage();
languageSelect.addEventListener("change", () => {
  locale = languageSelect.value;
  try { localStorage.setItem(localeKey, locale); } catch {}
  applyLanguage();
  document.dispatchEvent(new Event("luck-language-change"));
});
