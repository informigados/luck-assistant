"""Return actual web snippets with sources; never pretend a browser tab is a result."""
from __future__ import annotations

import logging
from urllib.parse import urlparse


def search_web(query: str) -> list[dict[str, str]]:
    try:
        from ddgs import DDGS
    except ImportError as exc:
        raise ValueError("A pesquisa web está indisponível. Consulte as instruções de instalação.") from exc
    try:
        rows = DDGS(timeout=10).text(query[:500], region="br-pt", max_results=5)
    except Exception as exc:
        logging.getLogger("luck").warning("Pesquisa indisponível: %s", type(exc).__name__)
        raise ValueError("Não consegui consultar a internet agora. Verifique a conexão e tente novamente.") from exc
    results = []
    for row in rows:
        url = str(row.get("href", ""))
        if urlparse(url).scheme not in {"http", "https"}:
            continue
        results.append({"title": str(row.get("title", ""))[:250],
                        "url": url, "snippet": str(row.get("body", ""))[:700]})
    return results
