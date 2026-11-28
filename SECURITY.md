# 🛡️ Security policy

## 🔒 Report a vulnerability

Use **Security → Report a vulnerability** when GitHub shows that option. If private reporting is unavailable, open an issue asking for a private contact channel. Share technical details through that private channel.

Include the Luck version, operating system, affected feature, impact, and enough detail for the maintainers to investigate. Remove credentials, personal paths and conversation content.

## 🎯 Scope

Report issues against the latest release or current source. Luck binds to loopback and uses origin checks and request validation. The trust boundary includes local programs running on the computer. Running it as a network service requires separate authentication and isolation.

Luck limits concurrent voice uploads and transcriptions and applies a deadline when reading request bodies. The online provider test reads the configured API key from the environment and requests the provider's model list without sending messages or chat history.

## 🔄 Windows updates

The Windows updater queries the public GitHub repository configured at installer build time. It checks the release version, asset name, download host, file size and SHA-256 digest from the GitHub API before opening the Windows installer. The user completes installation through the Windows setup prompts. The release repository and its maintainers are part of the update trust boundary. Publish immutable, Authenticode-signed release artifacts for public distribution where possible.
