from __future__ import annotations

import os
import platform
import re
import subprocess
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from .search import search_web


@dataclass
class CommandResult:
    handled: bool
    message: str
    action: str = "chat"
    should_shutdown: bool = False
    sources: list[dict[str, str]] = field(default_factory=list)


KNOWN_FOLDERS = {
    "area de trabalho": Path.home() / "Desktop",
    "desktop": Path.home() / "Desktop",
    "documentos": Path.home() / "Documents",
    "documents": Path.home() / "Documents",
    "downloads": Path.home() / "Downloads",
    "imagens": Path.home() / "Pictures",
    "pictures": Path.home() / "Pictures",
    "videos": Path.home() / "Videos",
    "musicas": Path.home() / "Music",
    "music": Path.home() / "Music",
}

KNOWN_APPS = {
    "bloco de notas": "notepad.exe",
    "notepad": "notepad.exe",
    "calculadora": "calc.exe",
    "calculator": "calc.exe",
    "explorer": "explorer.exe",
    "chrome": "chrome.exe",
    "edge": "msedge.exe",
    "vscode": "code.cmd",
    "visual studio code": "code.cmd",
}

DOCUMENT_EXTENSIONS = {
    ".csv", ".docx", ".gif", ".jpeg", ".jpg", ".json", ".md", ".mp3", ".mp4",
    ".odf", ".odp", ".ods", ".odt", ".pdf", ".png", ".pptx", ".txt",
    ".wav", ".webm", ".webp", ".xlsx",
}

MAC_APPS = {
    "bloco de notas": "TextEdit", "notepad": "TextEdit",
    "calculadora": "Calculator", "calculator": "Calculator",
    "explorer": "Finder", "chrome": "Google Chrome", "edge": "Microsoft Edge",
    "vscode": "Visual Studio Code", "visual studio code": "Visual Studio Code",
}


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFD", text.strip().lower())
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    return re.sub(r"\s+", " ", text)


def _open_path(path: Path, *, folder_only: bool = False) -> CommandResult:
    if not path.exists():
        return CommandResult(True, f"Não encontrei esse caminho: {path}", "open_path")
    if folder_only and not path.is_dir():
        return CommandResult(True, f"O caminho não é uma pasta: {path}", "open_path")
    try:
        resolved = path.resolve()
        if not resolved.is_dir() and (not resolved.is_file() or resolved.suffix.lower() not in DOCUMENT_EXTENSIONS):
            return CommandResult(True, "Use uma pasta, um documento compatível ou um aplicativo conhecido.", "open_path")
        if os.name == "nt":
            os.startfile(str(resolved))
        else:
            opener = "open" if platform.system() == "Darwin" else "xdg-open"
            subprocess.run([opener, str(resolved)], check=True, timeout=10, capture_output=True)
    except (OSError, RuntimeError, subprocess.SubprocessError):
        return CommandResult(True, f"Não consegui abrir o caminho: {path}", "open_path")
    return CommandResult(True, f"Abri: {path}", "open_path")


def _start_app(name: str) -> CommandResult:
    normalized = _normalize(name)
    executable = KNOWN_APPS.get(normalized)
    if not executable:
        return CommandResult(
            True,
            f"Não reconheço o aplicativo `{name.strip()}`. Use um aplicativo da lista segura configurada no Luck.",
            "open_app",
        )
    if os.name != "nt":
        mac_app = MAC_APPS.get(normalized)
        if platform.system() == "Darwin" and mac_app:
            try:
                subprocess.run(["open", "-a", mac_app], check=True, timeout=10, capture_output=True)
                return CommandResult(True, f"Abri o aplicativo: {name.strip()}", "open_app")
            except (OSError, subprocess.SubprocessError):
                pass
        return CommandResult(True, f"O aplicativo `{name.strip()}` não está disponível neste sistema.", "open_app")
    try:
        subprocess.Popen([executable], shell=False)
        return CommandResult(True, f"Abri o aplicativo: {name.strip()}", "open_app")
    except OSError:
        try:
            os.startfile(executable)
            return CommandResult(True, f"Abri o aplicativo: {name.strip()}", "open_app")
        except OSError:
            return CommandResult(True, f"Não consegui abrir `{name.strip()}`.", "open_app")


def _search_files(term: str, root: Path, max_results: int) -> CommandResult:
    term_normalized = _normalize(term)
    results: list[str] = []
    visited = 0

    if not root.exists():
        return CommandResult(True, f"A pasta de busca não existe: {root}", "find")

    for current_root, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            dirname
            for dirname in dirnames
            if dirname.lower() not in {"appdata", "node_modules", ".git", ".venv", "__pycache__"}
        ]
        for name in [*dirnames, *filenames]:
            if visited >= 20000:
                break
            visited += 1
            if term_normalized in _normalize(name):
                results.append(str(Path(current_root) / name))
                if len(results) >= max_results:
                    break
        if len(results) >= max_results or visited >= 20000:
            break

    if not results:
        return CommandResult(True, f"Não encontrei nada com `{term}` em {root}.", "find")

    joined = "\n".join(f"- {item}" for item in results)
    return CommandResult(True, f"Encontrei estes resultados:\n{joined}", "find")


def run_local_command(message: str, search_root: str, max_results: int, *, locale: str = "pt-BR") -> CommandResult:
    message = message.strip().rstrip(".!? ")
    normalized = _normalize(message)

    if normalized in {
        "encerrar", "desligar", "fechar", "fechar luck", "parar luck", "encerrar luck", "desligar luck",
        "close", "close luck", "quit", "quit luck", "shut down luck", "cerrar", "cerrar luck", "salir de luck",
    }:
        reply = {"en": "Closing Luck.", "es": "Cerrando Luck."}.get(locale, "Encerrando o Luck.")
        return CommandResult(True, reply, "shutdown", should_shutdown=True)

    if normalized in {"hora", "que horas sao", "me diga a hora", "time", "what time is it", "que hora es"}:
        time = datetime.now().strftime("%H:%M")
        reply = {"en": f"It's {time}.", "es": f"Son las {time}."}.get(locale, f"Agora são {time}.")
        return CommandResult(True, reply, "time")

    if normalized in {
        "data", "que dia e hoje", "qual e a data", "date", "what is today's date",
        "what is the date", "fecha", "que dia es hoy", "cual es la fecha",
    }:
        date = datetime.now()
        reply = {
            "en": f"Today's date is {date:%Y-%m-%d}.",
            "es": f"Hoy es {date:%d/%m/%Y}.",
        }.get(locale, f"Hoje é {date:%d/%m/%Y}.")
        return CommandResult(True, reply, "date")

    search_match = re.fullmatch(
        r"(?:(?:por favor|please),?\s+)?"
        r"(?:pesquise|pesquisa|pesquisar|procure na internet|buscar na internet|busque na internet|"
        r"search (?:the web|online) for|busca en internet|buscar en internet)\s+(.+)",
        message, re.IGNORECASE,
    )
    if search_match:
        query = search_match.group(1).strip()
        try:
            search = search_web(query) if locale == "pt-BR" else search_web(query, locale=locale)
        except ValueError as exc:
            return CommandResult(True, str(exc), "web_search_error")
        # Older integrations may still provide a plain list of sources.
        sources = search if isinstance(search, list) else search["results"]
        if isinstance(search, dict) and search.get("unavailable"):
            providers = ", ".join(row["name"] for row in search["providers"])
            message = {"en": f"Search providers unavailable ({providers}).",
                       "es": f"Proveedores de búsqueda no disponibles ({providers})."}.get(
                           locale, f"Provedores de busca indisponíveis ({providers}).")
            return CommandResult(True, message, "web_search_error")
        if not sources:
            reply = {
                "en": f"No results found for {query}.",
                "es": f"No encontré resultados para {query}.",
            }.get(locale, f"Não encontrei resultados para {query}.")
            return CommandResult(True, reply, "web_search")
        excerpts = "\n\n".join(f"{index}. {row['title']}\n{row['snippet']}" for index, row in enumerate(sources[:3], 1))
        header = {
            "en": f"Search results for {query}",
            "es": f"Resultados de la búsqueda de {query}",
        }.get(locale, f"Resultados da pesquisa por {query}")
        return CommandResult(True, f"{header}:\n\n{excerpts}", "web_search", sources=sources)

    folder_match = re.fullmatch(r"(?:abrir pasta|open folder|abrir carpeta)\s+(.+)", message, re.IGNORECASE)
    if folder_match:
        requested = folder_match.group(1).strip().strip('"')
        folder = KNOWN_FOLDERS.get(_normalize(requested)) or Path(requested).expanduser()
        return _open_path(folder, folder_only=True)

    open_match = re.fullmatch(r"(?:abrir|open)\s+(.+)", message, re.IGNORECASE)
    if open_match:
        requested = open_match.group(1).strip().strip('"')
        if _normalize(requested) in KNOWN_FOLDERS:
            return _open_path(KNOWN_FOLDERS[_normalize(requested)])
        if _normalize(requested) in KNOWN_APPS:
            return _start_app(requested)
        requested_path = Path(requested).expanduser()
        if requested_path.exists():
            return _open_path(requested_path)
        return _start_app(requested)

    find_match = re.fullmatch(
        r"(?:encontrar|localizar|procurar|find)\s+(?:(?:arquivo|pasta|archivo|carpeta|file|folder)\s+)?(.+)",
        message, re.IGNORECASE,
    )
    if find_match:
        term = find_match.group(1).strip()
        return _search_files(term, Path(search_root).expanduser(), max_results)

    if normalized in {"status", "status do luck", "luck status", "estado", "estado de luck"}:
        node = platform.node()
        reply = {
            "en": f"Luck is running on {node} using local Python.",
            "es": f"Luck está activo en {node} usando Python local.",
        }.get(locale, f"Luck está ativo em {node} usando Python local.")
        return CommandResult(True, reply, "status")

    return CommandResult(False, "", "chat")
