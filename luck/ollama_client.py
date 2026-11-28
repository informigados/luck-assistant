from __future__ import annotations

import asyncio
import json
import time
import urllib.error
import urllib.request
from typing import Callable

from .replies import ProviderReply, output_budget, reply_style, system_prompt

MAX_OLLAMA_RESPONSE = 10 * 1024 * 1024

class OllamaClient:
    _model_cache: dict[tuple[str, str], tuple[str, float]] = {}

    def __init__(self, base_url: str, model: str = "auto", *, locale: str = "pt-BR", response_style: str = "adaptive") -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.locale = locale
        self.response_style = response_style

    async def available(self) -> bool:
        return await asyncio.to_thread(self._available_sync)

    async def choose_model(self) -> str | None:
        return await asyncio.to_thread(self._choose_model_sync)

    async def chat(self, message: str, history: list[dict[str, str]], on_chunk: Callable[[str], None] | None = None) -> str:
        return await asyncio.to_thread(self._chat_sync, message, history, on_chunk)

    def _available_sync(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}/api/tags", timeout=2.5) as response:
                return response.status == 200
        except (OSError, urllib.error.URLError):
            return False

    def _choose_model_sync(self) -> str | None:
        now = time.monotonic()
        cache_key = (self.base_url, self.model)
        cached = self._model_cache.get(cache_key)
        if cached and now < cached[1]:
            return cached[0]

        names = self.installed_models()
        if not names:
            return None
        if self.model != "auto":
            for model in (self.model, f"{self.model}:latest"):
                if model in names:
                    return self._cache_model(cache_key, model)
            return None

        preferred = ("llama3.2", "llama3.1", "qwen2.5", "mistral", "gemma2")
        for prefix in preferred:
            for name in names:
                if name.startswith(prefix):
                    return self._cache_model(cache_key, name)
        return self._cache_model(cache_key, names[0])

    def installed_models(self) -> list[str] | None:
        try:
            with urllib.request.urlopen(f"{self.base_url}/api/tags", timeout=4) as response:
                raw_response = response.read(MAX_OLLAMA_RESPONSE + 1)
                if len(raw_response) > MAX_OLLAMA_RESPONSE:
                    return None
                payload = json.loads(raw_response)
            models = payload.get("models") if isinstance(payload, dict) else None
        except (OSError, ValueError, RecursionError):
            return None

        if not isinstance(models, list):
            return None
        return [
            item["name"] for item in models
            if isinstance(item, dict) and isinstance(item.get("name"), str) and 0 < len(item["name"]) <= 128
        ]

    def _cache_model(self, cache_key: tuple[str, str], model: str) -> str:
        self._model_cache[cache_key] = (model, time.monotonic() + 60)
        return model

    def _chat_sync(self, message: str, history: list[dict[str, str]], on_chunk=None) -> str:
        model = self._choose_model_sync()
        if not model:
            return {
                "en": "No local model found. Install Ollama and run `ollama pull llama3.2:3b`.",
                "es": "No encontré un modelo local. Instala Ollama y ejecuta `ollama pull llama3.2:3b`.",
            }.get(self.locale, (
                "Ainda não encontrei um modelo local no Ollama. "
                "Instale o Ollama e execute `ollama pull llama3.2:3b` para ativar a conversa por IA local."
            ))

        style = reply_style(message, self.response_style)
        messages = [{"role": "system", "content": system_prompt(self.locale, style)}]
        messages.extend(history[-12:])
        messages.append({"role": "user", "content": message})

        body = json.dumps(
            {"model": model, "messages": messages, "stream": bool(on_chunk),
             "options": {"num_predict": output_budget(style)}},
            ensure_ascii=False,
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        parts: list[str] = []
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                if on_chunk:
                    size = 0
                    while True:
                        line = response.readline(MAX_OLLAMA_RESPONSE + 1)
                        if not line:
                            raise ValueError("A resposta do modelo terminou antes da confirmação de conclusão.")
                        size += len(line)
                        if size > MAX_OLLAMA_RESPONSE:
                            raise ValueError("Resposta excedeu o limite.")
                        item = json.loads(line)
                        if not isinstance(item, dict) or item.get("error"):
                            raise ValueError("Modelo retornou erro.")
                        chunk = self._message_content(item)
                        if chunk:
                            parts.append(chunk)
                            on_chunk(chunk)
                        if item.get("done"):
                            break
                    if not parts:
                        raise ValueError("Sem resposta do modelo local.")
                    return ProviderReply("".join(parts).strip(), limited=item.get("done_reason") == "length")
                raw_response = response.read(MAX_OLLAMA_RESPONSE + 1)
                if len(raw_response) > MAX_OLLAMA_RESPONSE:
                    return "A resposta da IA local excedeu o limite de segurança."
                payload = json.loads(raw_response.decode("utf-8"))
        except (BrokenPipeError, ConnectionResetError) as exc:
            if on_chunk:
                raise
            return f"Não consegui falar com a IA local agora ({type(exc).__name__})."
        except (OSError, ValueError, RecursionError) as exc:
            if on_chunk:
                raise
            return f"Não consegui falar com a IA local agora ({type(exc).__name__})."

        return ProviderReply(self._message_content(payload).strip() or "Sem resposta do modelo local.",
                             limited=isinstance(payload, dict) and payload.get("done_reason") == "length")

    @staticmethod
    def _message_content(payload: object) -> str:
        message = payload.get("message") if isinstance(payload, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, str):
            return content.encode("utf-8", errors="replace").decode("utf-8")
        return ""
