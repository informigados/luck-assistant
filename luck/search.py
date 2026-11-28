"""Return actual web snippets with sources; never pretend a browser tab is a result."""
from __future__ import annotations

import logging
import html
import json
import re
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from . import __version__


def _ddgs(query, locale, period):
    from ddgs import DDGS

    region = {"pt-BR": "br-pt", "es": "es-es"}.get(locale, "us-en")
    rows = DDGS(timeout=8).text(query, region=region, timelimit=period, max_results=5)
    results = []
    for row in rows:
        url = str(row.get("href", ""))
        try:
            target = urlsplit(url)
            if target.scheme not in {"http", "https"} or not target.hostname or target.username:
                continue
        except ValueError:
            continue
        results.append({"title": str(row.get("title", ""))[:250],
                        "url": url[:1500], "snippet": str(row.get("body", ""))[:700], "provider": "DDGS"})
    return results


def _wikipedia(query, locale, _period):
    language = {"pt-BR": "pt", "es": "es"}.get(locale, "en")
    base = f"https://{language}.wikipedia.org"
    params = urlencode({"action": "query", "list": "search", "srsearch": query, "srlimit": 5,
                        "format": "json", "formatversion": 2})
    request = Request(f"{base}/w/api.php?{params}", headers={
        "User-Agent": f"LuckAssistant/{__version__} (https://github.com/informigados/luck-assistant)",
    })
    with urlopen(request, timeout=8) as response:
        raw = response.read(512 * 1024 + 1)
    if len(raw) > 512 * 1024:
        raise ValueError("Wikipedia response exceeds the limit.")
    data = json.loads(raw)
    if "error" in data:
        raise ValueError("Wikipedia search failed.")
    return [
        {"title": item["title"][:250], "url": f"{base}/?curid={item['pageid']}",
         "snippet": html.unescape(re.sub(r"<[^>]*>", "", item.get("snippet", "")))[:700],
         "provider": "Wikipedia"}
        for item in data.get("query", {}).get("search", [])
        if type(item.get("pageid")) is int and isinstance(item.get("title"), str)
    ]


def search_web(query: str, *, locale: str = "pt-BR", period: str | None = None, provider: str = "auto"):
    if provider not in {"auto", "ddgs", "wikipedia"} or period not in {None, "d", "w", "m", "y"}:
        raise ValueError("Invalid web search filters.")
    if provider == "wikipedia" and period:
        raise ValueError("Wikipedia does not support the date filter.")
    engines = {
        "auto": (("DDGS", _ddgs),) if period else (("DDGS", _ddgs), ("Wikipedia", _wikipedia)),
        "ddgs": (("DDGS", _ddgs),),
        "wikipedia": (("Wikipedia", _wikipedia),),
    }
    providers = []
    resolved = False
    for name, search in engines[provider]:
        try:
            rows = search(query[:500], locale, period)
            resolved = True
            providers.append({"name": name, "status": "ok" if rows else "empty"})
            if rows:
                return {"results": rows, "providers": providers}
        except Exception as exc:
            logging.getLogger("luck").warning("Pesquisa via %s: %s", name, type(exc).__name__)
            providers.append({"name": name, "status": "unavailable"})
    return {"results": [], "providers": providers, "unavailable": not resolved}
