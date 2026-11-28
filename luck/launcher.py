"""Start, discover, and stop the local Luck service."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser

from . import APP_NAME, __version__
from .config import DATA_DIR, INSTANCE_ID, ROOT_DIR, load_config

URL = "http://127.0.0.1:8765"
RUNTIME = DATA_DIR / "runtime.json"
LOCAL_HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def restore_url() -> None:
    global URL
    URL = "http://127.0.0.1:8765"
    try:
        port = int(json.loads(RUNTIME.read_text(encoding="utf-8"))["port"])
        if 8765 <= port <= 8865:
            URL = f"http://127.0.0.1:{port}"
    except (OSError, ValueError, KeyError, TypeError):
        pass


def server_pid() -> int | None:
    try:
        with LOCAL_HTTP.open(URL + "/api/health", timeout=1) as response:
            payload = json.load(response)
            if (
                isinstance(payload, dict)
                and payload.get("application") == "luck-assistente"
                and payload.get("instance") == INSTANCE_ID
                and type(payload.get("pid")) is int
                and payload["pid"] > 0
            ):
                return payload["pid"]
    except (OSError, ValueError):
        pass
    return None


def health() -> bool:
    return server_pid() is not None


def start_server(timeout: float = 30) -> bool:
    global URL
    restore_url()
    if health():
        return True
    preferred_port = int(URL.rsplit(":", 1)[1])
    for port in dict.fromkeys((preferred_port, *range(8765, 8866))):
        URL = f"http://127.0.0.1:{port}"
        if health():
            return True
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
                break
            except OSError:
                continue
    else:
        return False
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    frozen = getattr(sys, "frozen", False)
    command = [sys.executable, "--server"] if frozen else [sys.executable, "-m", "luck.server"]
    with (DATA_DIR / "startup.log").open("a", encoding="utf-8") as log:
        process = subprocess.Popen(
            command, cwd=Path(sys.executable).parent if frozen else ROOT_DIR,
            stdout=log, stderr=log,
            env={**os.environ, "LUCK_PORT": str(port), "PYINSTALLER_RESET_ENVIRONMENT": "1"},
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            start_new_session=os.name != "nt",
        )
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if health():
            RUNTIME.write_text(json.dumps({"port": port}), encoding="utf-8")
            return True
        if process.poll() is not None:
            return health()
        time.sleep(0.25)
    if process.poll() is None:
        process.terminate()
    return False


def stop_server() -> bool:
    pid = server_pid()
    if not pid:
        return True
    if os.name == "nt":
        # Wait for Windows to release the executable before upgrades or removal.
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        kernel.WaitForSingleObject.restype = wintypes.DWORD
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        process_handle = kernel.OpenProcess(0x00100000, False, pid)
    else:
        process_handle = None
    request = urllib.request.Request(URL + "/api/shutdown", data=b"{}", headers={
        "Content-Type": "application/json",
        "X-Requested-With": "LuckFrontend",
    })
    try:
        try:
            with LOCAL_HTTP.open(request, timeout=3) as response:
                if not json.load(response).get("ok"):
                    return False
        except (OSError, ValueError):
            if health():
                return False
        if process_handle:
            return kernel.WaitForSingleObject(process_handle, 8000) == 0
    finally:
        if process_handle:
            kernel.CloseHandle(process_handle)
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if not health():
            return True
        time.sleep(0.2)
    return False


def ensure_local_ai() -> None:
    config = load_config()
    if config.ai_mode != "local" or config.ollama_url not in {"http://127.0.0.1:11434", "http://localhost:11434"}:
        return
    try:
        with LOCAL_HTTP.open(config.ollama_url + "/api/tags", timeout=1):
            return
    except OSError:
        pass
    executable = shutil.which("ollama")
    if not executable:
        candidate = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Ollama/ollama.exe"
        if candidate.is_file():
            executable = str(candidate)
    if executable:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with (DATA_DIR / "ollama-startup.log").open("a", encoding="utf-8") as log:
            subprocess.Popen([executable, "serve"], stdout=log, stderr=log,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def main() -> int:
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--browser", action="store_true", help="Open the default web browser")
    parser.add_argument("--desktop", action="store_true", help="Open the Windows desktop window")
    parser.add_argument("--tray", action="store_true", help="Start in the Windows notification area")
    parser.add_argument("--diagnostico", action="store_true")
    parser.add_argument("--parar", action="store_true")
    parser.add_argument("--server", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.server:
        from .server import main as run_server
        run_server()
        return 0
    restore_url()
    if args.parar:
        return 0 if stop_server() else 1
    if args.diagnostico:
        print(f"Python: {sys.version.split()[0]}\nExecutavel: {sys.executable}\nDados: {DATA_DIR}")
        print(f"Servidor: {'ativo' if health() else 'indisponivel'}")
        print(f"Ollama: {shutil.which('ollama') or 'nao encontrado'}")
        from .voice import voice_capabilities
        print(json.dumps(voice_capabilities(), ensure_ascii=True, indent=2))
        return 0
    try:
        ensure_local_ai()
        started = start_server()
    except OSError as exc:
        print(f"Falha ao iniciar: {exc}", file=sys.stderr)
        return 1
    if not started:
        print(f"Falha ao iniciar. Consulte {DATA_DIR / 'startup.log'} e {DATA_DIR / 'luck.log'}.")
        return 1
    print(f"Luck ativo: {URL}")
    if args.no_browser:
        return 0
    if os.name == "nt" and not args.browser and (args.desktop or args.tray or getattr(sys, "frozen", False)):
        try:
            from .desktop import open_desktop
            open_desktop(URL, health, background=args.tray)
            return 0
        except Exception:
            import traceback
            with (DATA_DIR / "desktop.log").open("a", encoding="utf-8") as log:
                traceback.print_exc(file=log)
    if not webbrowser.open(URL):
        print(f"Open this address in your browser: {URL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
