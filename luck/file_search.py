"""Bounded local file lookup with an explicit name or text-content scope."""
from __future__ import annotations

import os
from pathlib import Path
import re
import stat
import time
import unicodedata


TEXT_EXTENSIONS = {".txt", ".md", ".rst", ".csv", ".json"}
SKIP_DIRECTORIES = {"appdata", "node_modules", "__pycache__"}
MAX_READ = 256 * 1024
MAX_TOTAL_READ = 24 * 1024 * 1024


def _normalize(value):
    return "".join(char for char in unicodedata.normalize("NFD", value.casefold())
                   if unicodedata.category(char) != "Mn")


def _safe_stat(path):
    details = path.lstat()
    if stat.S_ISLNK(details.st_mode) or getattr(details, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("Linked paths are excluded from file search.")
    return details


def _scope(root, folder):
    path = root.resolve(strict=True)
    parts = re.split(r"[/\\]", folder) if folder else []
    if any(not part or part in {".", ".."} or ":" in part or "\x00" in part for part in parts):
        raise ValueError("Use a relative folder within the configured search root.")
    for part in parts:
        path = path / part
        if not stat.S_ISDIR(_safe_stat(path).st_mode):
            raise ValueError("The search folder must be a directory.")
    return path


def search_files(root: Path, query: str, *, folder="", extension="", mode="name", limit=25):
    if mode not in {"name", "content"}:
        raise ValueError("Choose name or text content.")
    extension = extension.strip().casefold().removeprefix(".")
    if extension and not re.fullmatch(r"[a-z0-9]{1,12}", extension):
        raise ValueError("Use a single file extension such as txt or pdf.")
    if mode == "content" and extension and f".{extension}" not in TEXT_EXTENSIONS:
        raise ValueError("Content search supports TXT, MD, RST, CSV and JSON.")
    try:
        base = _scope(root, folder.strip())
    except (OSError, RuntimeError) as exc:
        raise ValueError("The search folder could not be opened.") from exc

    term = _normalize(query.strip())
    if not term:
        raise ValueError("Enter a search term.")
    matches = []
    pending = [base]
    visited = total_read = 0
    deadline = time.monotonic() + 4
    truncated = False
    while pending and not truncated:
        try:
            current = pending.pop()
            _safe_stat(current)
            if not current.resolve(strict=True).is_relative_to(base):
                continue
            with os.scandir(current) as entries:
                for entry in entries:
                    visited += 1
                    if visited > 20_000 or time.monotonic() >= deadline:
                        truncated = True
                        break
                    if entry.name.startswith("."):
                        continue
                    path = Path(entry.path)
                    try:
                        details = _safe_stat(path)
                        if stat.S_ISDIR(details.st_mode):
                            if path.name.casefold() not in SKIP_DIRECTORIES:
                                pending.append(path)
                            continue
                        if not stat.S_ISREG(details.st_mode) or (extension and path.suffix.casefold() != f".{extension}"):
                            continue
                        if mode == "content":
                            if path.suffix.casefold() not in TEXT_EXTENSIONS or details.st_size > MAX_READ:
                                continue
                            if not path.resolve(strict=True).is_relative_to(base):
                                continue
                            with path.open("rb") as file:
                                raw = file.read(MAX_READ + 1)
                            total_read += len(raw)
                            if total_read > MAX_TOTAL_READ:
                                truncated = True
                                break
                            if len(raw) > MAX_READ or b"\x00" in raw:
                                continue
                            subject = raw.decode("utf-8-sig", errors="replace")
                        else:
                            subject = path.name
                        if term in _normalize(subject):
                            matches.append({"name": path.name, "path": str(path.relative_to(base))})
                            if len(matches) >= limit:
                                truncated = True
                                break
                    except (ValueError, OSError):
                        continue
        except (ValueError, OSError, RuntimeError):
            continue
    return {"results": matches, "truncated": truncated, "visited": visited}
