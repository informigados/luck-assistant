"""Check and launch verified Windows updates from the installed GitHub channel."""
from __future__ import annotations

import configparser
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import __version__
from .config import DATA_DIR

VERSION_PATTERN = r"(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})"
MAX_DOWNLOAD = 128 * 1024 * 1024
UPDATE_LOCK = threading.Lock()


class UpdateError(ValueError):
    pass


class GitHubRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != "https" or target.netloc not in {
            "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com",
        }:
            raise UpdateError("GitHub redirected to an unexpected download host.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


HTTP = build_opener(GitHubRedirect())


@dataclass(frozen=True)
class Release:
    version: str
    name: str
    url: str
    size: int
    digest: str


def installed_repository() -> str | None:
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return None
    channel = Path(sys.executable).parent / "update-channel.ini"
    config = configparser.ConfigParser(interpolation=None)
    try:
        config.read(channel, encoding="utf-8-sig")
        target = config.get("updates", "repository", fallback="").strip()
    except (configparser.Error, OSError, UnicodeError):
        return None
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}", target):
        if target.split("/")[1] not in {".", ".."}:
            return target
    return None


def status() -> dict[str, object]:
    repository = installed_repository()
    return {"current_version": __version__, "enabled": repository is not None, "repository": repository}


def parse_release(payload: object, repository: str) -> Release | None:
    if not isinstance(payload, dict):
        raise UpdateError("GitHub returned invalid release information.")
    tag = payload.get("tag_name")
    match = re.fullmatch("v" + VERSION_PATTERN, tag) if isinstance(tag, str) else None
    if not match or payload.get("draft") or payload.get("prerelease"):
        raise UpdateError("The latest release must be a stable vMAJOR.MINOR.PATCH tag.")
    if tuple(map(int, match.groups())) <= tuple(map(int, __version__.split("."))):
        return None
    version = tag[1:]
    name = f"Luck-Setup-{version}-windows-x64.exe"
    url = f"https://github.com/{repository}/releases/download/{tag}/{name}"
    assets = payload.get("assets")
    if isinstance(assets, list):
        for asset in assets:
            if not isinstance(asset, dict) or asset.get("name") != name:
                continue
            size, digest = asset.get("size"), asset.get("digest")
            if (asset.get("state") == "uploaded" and asset.get("browser_download_url") == url
                    and type(size) is int and 0 < size <= MAX_DOWNLOAD
                    and isinstance(digest, str) and re.fullmatch(r"sha256:[a-f0-9]{64}", digest)):
                return Release(version, name, url, size, digest[7:])
    raise UpdateError("The release is missing a verified Windows installer.")


def fetch_release(repository: str) -> dict:
    request = Request(f"https://api.github.com/repos/{repository}/releases/latest", headers={
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2026-03-10",
        "User-Agent": f"Luck-Assistant/{__version__}",
    })
    try:
        with HTTP.open(request, timeout=12) as response:
            if response.geturl() != request.full_url:
                raise UpdateError("The configured GitHub repository moved. Install from the new repository manually.")
            raw = response.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise UpdateError("GitHub release information exceeds the allowed size.")
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise UpdateError("GitHub returned invalid release information.")
        return payload
    except HTTPError as exc:
        exc.close()
        if exc.code == 404:
            raise UpdateError("No public stable release found for this repository.") from exc
        raise UpdateError(f"GitHub could not check for updates (HTTP {exc.code}).") from exc
    except (OSError, json.JSONDecodeError, UnicodeError, RecursionError) as exc:
        raise UpdateError("Could not read release information from GitHub.") from exc


def latest_release(repository: str) -> Release | None:
    return parse_release(fetch_release(repository), repository)


def download(release: Release, target: Path) -> None:
    checksum = hashlib.sha256()
    received = 0
    deadline = time.monotonic() + 105
    request = Request(release.url, headers={"User-Agent": f"Luck-Assistant/{__version__}"})
    with HTTP.open(request, timeout=12) as response, target.open("xb") as output:
        while block := response.read(128 * 1024):
            received += len(block)
            if received > release.size or time.monotonic() > deadline:
                raise UpdateError("The installer exceeded the expected download size or time.")
            checksum.update(block)
            output.write(block)
    if received != release.size or checksum.hexdigest() != release.digest:
        raise UpdateError("The downloaded installer failed SHA-256 verification.")


def check() -> dict[str, object]:
    result = status()
    repository = result["repository"]
    if not isinstance(repository, str):
        return result
    payload = fetch_release(repository)
    release = parse_release(payload, repository)
    return {**result, "version": release.version if release else None, "latest_version": payload["tag_name"][1:]}


def install(version: str) -> None:
    repository = installed_repository()
    if repository is None:
        raise UpdateError("Updates are unavailable in this installation.")
    if not UPDATE_LOCK.acquire(blocking=False):
        raise UpdateError("An update download is already running.")
    installer = None
    launched = False
    try:
        release = latest_release(repository)
        if release is None or release.version != version:
            raise UpdateError("The available release changed. Check again before installing.")
        cache = DATA_DIR / "updates"
        cache.mkdir(parents=True, exist_ok=True)
        installer = Path(tempfile.mkdtemp(prefix="luck-", dir=cache)) / release.name
        download(release, installer)
        # Preserve Windows' Internet-origin prompts when opening a downloaded executable.
        Path(f"{installer}:Zone.Identifier").write_text("[ZoneTransfer]\r\nZoneId=3\r\n", encoding="ascii")
        os.startfile(str(installer))
        launched = True
    except OSError as exc:
        raise UpdateError("Could not download or open the installer.") from exc
    finally:
        try:
            if installer is not None and not launched:
                installer.unlink(missing_ok=True)
                installer.parent.rmdir()
        finally:
            UPDATE_LOCK.release()
