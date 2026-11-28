from __future__ import annotations

import asyncio
import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable

from .ollama_client import MAX_OLLAMA_RESPONSE
from .replies import ProviderReply, reply_style, system_prompt


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _open_provider(request, timeout):
    handlers = [_NoRedirect()]
    if request.type == "http":
        handlers.append(urllib.request.ProxyHandler({}))
    return urllib.request.build_opener(*handlers).open(request, timeout=timeout)


class OnlineAIClient:
    def __init__(self, base_url: str, model: str, key_env: str, *, locale: str = "pt-BR", response_style: str = "adaptive") -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.key_env = key_env
        self.locale = locale
        self.response_style = response_style

    async def chat(self, message: str, history: list[dict[str, str]], on_chunk: Callable[[str], None] | None = None) -> str:
        return await asyncio.to_thread(self._chat_sync, message, history, on_chunk)

    def check_connection(self) -> str:
        """Check model discovery without sending a prompt or returning provider data."""
        key = os.environ.get(self.key_env, "").strip()
        if not key:
            return "missing_key"
        request = urllib.request.Request(f"{self.base_url}/models", headers={
            "Authorization": f"Bearer {key}", "Accept": "application/json",
        })
        deadline = time.monotonic() + 12
        try:
            with _open_provider(request, timeout=6) as response:
                raw = bytearray()
                while block := response.read1(65536):
                    raw.extend(block)
                    if len(raw) > 1024 * 1024 or time.monotonic() >= deadline:
                        return "unavailable"
                payload = json.loads(raw)
        except urllib.error.HTTPError as error:
            error.close()
            if error.code in {401, 403}:
                return "rejected"
            if error.code in {404, 405, 501}:
                return "unsupported"
            return "unavailable"
        except (OSError, ValueError, RecursionError):
            return "unavailable"
        models = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(models, list):
            return "unsupported"
        return "ready" if any(isinstance(item, dict) and item.get("id") == self.model for item in models) else "model_missing"

    def _chat_sync(self, message: str, history: list[dict[str, str]], on_chunk=None) -> str:
        api_key = os.environ.get(self.key_env, "").strip()
        if not api_key:
            return {
                "en": f"Set the `{self.key_env}` environment variable to use online AI.",
                "es": f"Configura la variable de entorno `{self.key_env}` para usar la IA en línea.",
            }.get(self.locale, f"Configure a variável de ambiente `{self.key_env}` para usar a IA online.")

        messages = [{"role": "system", "content": system_prompt(self.locale, reply_style(message, self.response_style))}]
        messages.extend(history[-12:])
        messages.append({"role": "user", "content": message})
        body = json.dumps(
            {"model": self.model, "messages": messages, "stream": on_chunk is not None},
            ensure_ascii=False,
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with _open_provider(request, timeout=90) as response:
                if on_chunk and response.headers.get_content_type() == "text/event-stream":
                    return _read_stream(response, on_chunk)
                raw = response.read(MAX_OLLAMA_RESPONSE + 1)
                if len(raw) > MAX_OLLAMA_RESPONSE:
                    return {
                        "en": "The online AI response exceeded the size limit.",
                        "es": "La respuesta de la IA en línea superó el límite de tamaño.",
                    }.get(self.locale, "A resposta da IA online excedeu o limite de segurança.")
                payload = json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            exc.close()
            if on_chunk and (exc.code in {408, 429} or exc.code >= 500):
                raise
            return {
                "en": f"Online AI rejected the request (HTTP {exc.code}).",
                "es": f"La IA en línea rechazó la solicitud (HTTP {exc.code}).",
            }.get(self.locale, f"A IA online recusou a solicitação (HTTP {exc.code}).")
        except (OSError, ValueError, RecursionError):
            if on_chunk:
                raise
            return {
                "en": "I couldn't reach online AI. Try again in a moment.",
                "es": "No pude comunicarme con la IA en línea. Inténtalo de nuevo en unos instantes.",
            }.get(self.locale, "Não consegui falar com a IA online agora. Tente novamente em alguns instantes.")

        choices = payload.get("choices") if isinstance(payload, dict) else None
        if isinstance(choices, list) and choices and isinstance(choices[0], dict):
            message = choices[0].get("message")
            content = message.get("content") if isinstance(message, dict) else None
            if isinstance(content, str) and content.strip():
                return ProviderReply(content.encode("utf-8", errors="replace").decode("utf-8").strip(),
                                     limited=choices[0].get("finish_reason") == "length")
        return {
            "en": "Online AI returned no usable response.",
            "es": "La IA en línea no devolvió una respuesta utilizable.",
        }.get(self.locale, "A IA online não retornou uma resposta utilizável.")


def _read_stream(response, on_chunk: Callable[[str], None]) -> str:
    """Read Chat Completions SSE, including multi-line data fields."""
    size = 0
    fields: list[bytes] = []
    parts: list[str] = []
    finished = False
    limited = False
    while line := response.readline(MAX_OLLAMA_RESPONSE + 1):
        size += len(line)
        if size > MAX_OLLAMA_RESPONSE:
            raise ValueError("Online response exceeds the allowed size.")
        field, _, value = line.rstrip(b"\r\n").partition(b":")
        if field == b"data":
            fields.append(value.removeprefix(b" "))
        if field or line.startswith(b":") or not fields:
            continue
        event = b"\n".join(fields)
        fields.clear()
        if event == b"[DONE]":
            finished = True
            break
        payload = json.loads(event)
        if not isinstance(payload, dict) or payload.get("error"):
            raise ValueError("Online AI rejected the stream.")
        choices = payload.get("choices") or []
        if not isinstance(choices, list) or not choices:
            continue
        choice = choices[0]
        if not isinstance(choice, dict):
            raise ValueError("Invalid online AI stream choice.")
        delta = choice.get("delta") or {}
        if not isinstance(delta, dict):
            raise ValueError("Invalid online AI stream delta.")
        content = delta.get("content")
        if isinstance(content, str) and content:
            cleaned = content.encode("utf-8", errors="replace").decode("utf-8")
            parts.append(cleaned)
            on_chunk(cleaned)
        if choice.get("finish_reason"):
            finished = True
            limited |= choice["finish_reason"] == "length"
    if not finished or not parts:
        raise ValueError("Online AI did not complete a usable reply.")
    return ProviderReply("".join(parts).strip(), limited=limited)
