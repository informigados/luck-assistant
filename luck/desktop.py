"""Windows desktop window for the local Luck interface."""
from __future__ import annotations

import ctypes
import logging
import threading

from . import APP_NAME
from .config import DATA_DIR


def open_desktop(url, health, *, background=False) -> None:
    import webview
    from webview.platforms import winforms

    if not winforms.is_chromium:
        raise RuntimeError("Microsoft Edge WebView2 is unavailable.")

    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Luck.Assistente.Desktop")
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    webview.settings["ALLOW_DOWNLOADS"] = True
    window = webview.create_window(
        APP_NAME, url=url, width=1280, height=850, min_size=(340, 480),
        frameless=False, resizable=True, hidden=background,
    )
    closed = threading.Event()
    window.events.closed += closed.set

    def watch_service() -> None:
        while not closed.wait(1):
            if not health() and not closed.wait(1) and not health():
                window.destroy()
                return

    def start_tasks() -> None:
        if not background:
            watch_service()
            return
        from .tray import run_tray

        monitor = threading.Thread(target=watch_service, daemon=True)
        monitor.start()
        try:
            run_tray(window, closed)
        except Exception:
            logging.getLogger("luck").exception("A bandeja não pôde ser iniciada.")
            if not closed.is_set():
                window.show()
            monitor.join()

    webview.start(start_tasks, gui="edgechromium", private_mode=False, storage_path=str(DATA_DIR / "webview"))
