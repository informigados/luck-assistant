"""Windows desktop window for the local Luck interface."""
from __future__ import annotations

import ctypes
import threading

from . import APP_NAME
from .config import DATA_DIR


def open_desktop(url, health) -> None:
    import webview
    from webview.platforms import winforms

    if not winforms.is_chromium:
        raise RuntimeError("Microsoft Edge WebView2 is unavailable.")

    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Luck.Assistente.Desktop")
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    webview.settings["ALLOW_DOWNLOADS"] = True
    window = webview.create_window(
        APP_NAME, url=url, width=1280, height=850, min_size=(340, 480),
        frameless=False, resizable=True,
    )
    closed = threading.Event()
    window.events.closed += closed.set

    def watch_service() -> None:
        while not closed.wait(1):
            if not health() and not closed.wait(1) and not health():
                window.destroy()
                return

    webview.start(watch_service, gui="edgechromium", private_mode=False, storage_path=str(DATA_DIR / "webview"))
