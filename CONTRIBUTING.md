# Contributing

Open an issue for changes that affect the desktop package, browsing, updates, privacy, or AI behavior. Include the use case and the expected result. For a focused fix, a pull request with that context is enough.

## Local setup

Use Python 3.11 or newer and Node.js for JavaScript syntax checks. Activate a virtual environment, then run these commands from the project root.

```console
python -m pip install -e .
python -m compileall -q luck
node --check luck/web/app.js
node --check luck/web/i18n.js
node --check luck/web/updates.js
```

- Keep UI strings in the localization catalog and verify English, Brazilian Portuguese, and Spanish. Test keyboard navigation and narrow widths for interface changes.
- Keep AI and networking tests independent of credentials and external services. Use a temporary `LUCK_DATA_DIR` for integration tests.
- Check the installer, updater, and Windows shortcuts in a clean Windows test account. See the [packaging guide](packaging/README.md) for the build and smoke tests.
- Keep user data, logs, API keys, and generated binaries out of commits. Describe how you tested the change in the pull request.

For a vulnerability report, follow [SECURITY.md](SECURITY.md).
