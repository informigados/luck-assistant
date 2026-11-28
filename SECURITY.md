# Security policy

## Report a vulnerability

Use **Security → Report a vulnerability** in the GitHub repository. The maintainers should enable private vulnerability reporting when setting up the repository. If private reporting is unavailable, ask for a private contact channel without posting technical details.

Include the Luck version, operating system, affected feature, impact, and enough detail for the maintainers to investigate. Remove credentials, personal paths and conversation content.

## Scope

Report issues against the latest release or current source. Luck binds to loopback and uses origin checks and request validation. The trust boundary includes local programs running on the computer. Running it as a network service requires separate authentication and isolation.

The Windows updater queries the public GitHub repository configured at installer build time. It checks the release version, asset name, download host, file size and SHA-256 digest from the GitHub API before opening the Windows installer. The update does not run silently or bypass Windows prompts. The release repository and its maintainers are part of the update trust boundary. Publish immutable, Authenticode-signed release artifacts for public distribution where possible.
