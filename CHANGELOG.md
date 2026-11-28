# Changelog

## 1.2.0

- Conversation saving and retention are aligned in one row when space permits.
- First-run shortcuts for AI and voice, plus online provider verification without sending messages or history.
- Activity labels and operation feedback now follow the selected interface language.
- Concurrent voice uploads and transcriptions are limited, with a total deadline for reading request bodies.
- A Windows dependency audit produces package metadata and a CycloneDX report for the standard and offline voice builds.

## 1.1.0

- Named conversations with versioned JSON backups, import, and optional retention in the browser profile.
- Retry for interrupted replies, online streaming, and visibility into context and output limits.
- Web search providers and date filter, scoped local file content search, and local reminders.
- Optional Windows tray launch with the Ctrl+Alt+L shortcut.
- Help and About tabs in English, Brazilian Portuguese, and Spanish. About includes author photos, project links, the installed version, and update controls.
- Opt-in Windows tray reminders and a separate offline voice installer with verified Whisper downloads.
- WinGet manifest generation for the finalized standard Windows installer.
- Consistent action icons and spacing across chat, settings, tools, and updates.

## 1.0.0

First public release of Luck Assistant.

- Windows x64 installer with a native window, desktop and Start menu shortcuts, and an entry in Windows Installed apps.
- English by default, with Brazilian Portuguese and Spanish available.
- Local Ollama chat, compatible online providers, voice, local commands, and web search with sources.
- Adaptive reply length, cancellation, Ollama model discovery, and optional history, context restoration, and JSON export.
- Windows update checks via GitHub Releases, with installer verification before launch.
