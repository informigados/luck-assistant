<img src="luck/web/assets/luck-icon.svg" width="88" height="88" alt="Luck logo">

# Luck Assistant

Luck is a personal desktop assistant for chat, voice, web searches with sources, and local commands. It works with Ollama, a compatible online AI provider, or with AI turned off. English is the default. Brazilian Portuguese and Spanish are available in **Preferences**.

[![Latest GitHub release](https://img.shields.io/github/v/release/informigados/luck-assistant?logo=github)](https://github.com/informigados/luck-assistant/releases/latest)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](#-run-from-source)
[![Windows x64](https://img.shields.io/badge/Installer-Windows%20x64-0078D4)](#-install-on-windows)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

![Luck Assistant in English showing a saved conversation, quick commands, and web search results](.github/images/luck-assistant-en.png)

## 🖥️ Install on Windows

1. Download the Windows x64 installer (`Luck-Setup-<version>-windows-x64.exe`) from the [latest release](https://github.com/informigados/luck-assistant/releases/latest). Compare its SHA-256 hash with the checksum file listed on the release page before running it.
2. Start **Luck Assistant** from the desktop or Start menu. The installer also registers the app in **Settings → Apps → Installed apps** and **Control Panel → Programs and Features**. The desktop window has standard minimize, maximize, and close buttons. To keep Luck on the taskbar, open it and choose **Pin to taskbar** on its icon.
3. Open **About → System updates** to see the installed version, the latest published version, and the date of the last successful check. The official Windows installer uses this repository’s GitHub Releases as its update channel.

The Windows installer includes Python and opens a desktop window using Microsoft Edge WebView2. When the runtime is unavailable, Luck opens the default browser. For browser-specific microphone support, run `Luck.exe --browser` from the installation directory. The desktop window and the browser use separate storage for language and saved conversations.

## 💬 Talk to Luck

- Open **Getting started** in **Settings** for shortcuts to AI and voice setup.
- Try **Time**, **Downloads**, or **Search** in the quick actions. If the wake word is required, start typed and spoken messages with `Luck,`. Change this under **Activation and system**.
- For local AI, install Ollama and download a model, for example `ollama pull llama3.2:3b`. **Test Ollama connection** checks the saved address and lists installed models. Luck streams replies with a **Cancel reply** control. A custom Ollama address receives the prompt and recent context.
- Under **Reply length**, choose **Adaptive**, **Short**, **Medium**, or **Detailed**. Adaptive uses brief answers for simple prompts and more space when the task calls for it. You can also ask for a one-sentence explanation or a step-by-step answer in the message.
- For online AI, set a compatible chat completions endpoint and define `LUCK_ONLINE_API_KEY` before starting Luck, or select another environment variable ending in `_API_KEY`. The remote endpoint must use HTTPS. After saving the settings, use **Test provider access** to see whether the configured model appears in the provider's model list, without sending a message or chat history. The provider receives your message and recent context when you chat.
- Select **Talk** and grant microphone access if prompted. Recognition in a browser or desktop web runtime depends on its supported speech services. On Windows, native voices are available for playback. For offline transcription, use the Python installation with `pip install ".[voz]"` and select **Whisper**.

## 🧰 Conversations and tools

- Open **Conversation options** to enable saved conversations and choose a retention period next to the save control. Use **New conversation** to start another chat, and **Back up all** or **Import** to move saved conversations as JSON.
- Open **Tools** to search the web by provider and date, find files by name or text in your configured folder, and create reminders. On Windows, enable reminder notifications and start Luck in tray mode to receive due reminders.
- Open **Help** for tips on AI, voice, conversations, and search. **About** shows version and update information, the authors, and the project link.

## 🔧 Run from source

On Windows, `Luck.bat` offers an interactive setup for Python, Ollama, and offline speech. For Python 3.11+ on Windows, Linux, or macOS, create and activate a virtual environment, then run these commands.

```console
python -m pip install .
luck
```

Use `luck --no-browser` for a background server, `luck --diagnostico` for diagnostics, and `luck --parar` to stop it. See the [packaging guide](packaging/README.md) for Linux and macOS build targets.

## 🔒 Where your data stays

Luck listens on `127.0.0.1` and is designed for single-user use on your computer. Local processes can call its API. Searches and browser speech may use external services. Local chat stays on your computer when Ollama runs there. Use **Save chat in this browser** to opt into chat history and **Export** to save a JSON copy. To include up to 12 recent saved messages in the next AI request, choose **Resume context** before sending a message in a reopened conversation.

| Installation | Data directory |
|---|---|
| Source checkout | `data/` |
| Windows installer or installed Python package | `%LOCALAPPDATA%\Luck` |
| Linux installed package | `$XDG_DATA_HOME/luck` or `~/.local/share/luck` |
| macOS installed package | `~/Library/Application Support/Luck` |

Use `LUCK_DATA_DIR` to select another profile. To migrate from a source checkout, close both copies, back up the destination, and copy `config.json` and any `voices/` and `bin/` directories you use. Preferences are kept when the Windows installer updates or removes the app.

## 📝 Changelog

See the [changelog](CHANGELOG.md) for version history and the [latest release](https://github.com/informigados/luck-assistant/releases/latest) for downloads.

## 🤝 Contributing

Contributions are welcome. Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) before opening a pull request.

For security reports, see [`SECURITY.md`](SECURITY.md).

## 👥 Authors

- [Alex Brito](https://github.com/alexbritodev)
- [INformigados](https://github.com/informigados)

## 📄 License

This project is licensed under the [MIT License](LICENSE).
