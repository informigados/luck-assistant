from __future__ import annotations

import re
import threading
from collections import OrderedDict
from dataclasses import asdict
from datetime import datetime

from .ai_client import OnlineAIClient
from .commands import run_local_command
from .config import LuckConfig, load_config, save_config, validate_config
from .ollama_client import OllamaClient


class ReplyCancelled(Exception):
    pass


class LuckAssistant:
    def __init__(self) -> None:
        self.config = load_config()
        self.started_at = datetime.now()
        self._histories: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
        self._active_sessions: dict[str, threading.Event] = {}
        self._completed_replies: OrderedDict[tuple[str, str], tuple[str, dict]] = OrderedDict()
        self.events: list[dict[str, str]] = []
        self._lock = threading.RLock()
        self._chat_slots = threading.BoundedSemaphore(value=2)

    def status(self) -> dict[str, object]:
        with self._lock:
            return {
                "running": True,
                "wake_word": self.config.wake_word,
                "started_at": self.started_at.isoformat(timespec="seconds"),
                "config": asdict(self.config),
                "events": self.events[-40:],
            }

    def update_config(self, updates: dict[str, object]) -> LuckConfig:
        with self._lock:
            current = asdict(self.config)
            current.update({key: value for key, value in updates.items() if key in current and value is not None})
            updated = validate_config(current)
            if not updated.wake_word:
                updated.require_wake_word = False
            save_config(updated)
            if any(getattr(self.config, key) != getattr(updated, key) for key in (
                "ai_mode", "ollama_url", "ollama_model", "online_ai_url",
                "online_ai_model", "online_ai_key_env",
            )):
                self._histories.clear()
                self._completed_replies.clear()
            self.config = updated
            self._event("config", "Configuração atualizada.")
            return self.config

    def reset_conversation(self, session_id: str) -> None:
        with self._lock:
            self._histories.pop(session_id, None)
            for key in [key for key in self._completed_replies if key[0] == session_id]:
                del self._completed_replies[key]

    def cancel_reply(self, session_id: str) -> None:
        with self._lock:
            active_reply = self._active_sessions.get(session_id)
            if active_reply is not None:
                active_reply.set()

    def resume_conversation(self, session_id: str, messages: object) -> None:
        if not isinstance(messages, list) or not 1 <= len(messages) <= 12:
            raise ValueError("Select between 1 and 12 recent messages.")
        history = []
        for message in messages:
            if not isinstance(message, dict) or message.get("role") not in ("user", "assistant"):
                raise ValueError("Invalid conversation message.")
            content = message.get("content")
            if not isinstance(content, str) or not content.strip() or len(content) > 8000:
                raise ValueError("Invalid conversation content.")
            history.append({"role": message["role"], "content": content})
        with self._lock:
            if self.config.ai_mode == "off":
                raise ValueError("Enable AI before resuming context.")
            if session_id in self._active_sessions or self._histories.get(session_id):
                raise ValueError("Context can only be resumed before starting a new conversation.")
            self._histories[session_id] = history
            self._histories.move_to_end(session_id)
            if len(self._histories) > 16:
                self._histories.popitem(last=False)

    async def handle_message(
        self, text: str, on_chunk=None, *, locale: str = "pt-BR", session_id: str = "legacy",
        request_id: str | None = None, retry: bool = False,
    ) -> dict[str, object]:
        text = text.strip()
        if len(text) > 8000:
            raise ValueError("A mensagem deve ter no máximo 8000 caracteres.")
        if not text:
            return {"activated": False, "response": {
                "en": "Enter a command or message.",
                "es": "Escribe un comando o un mensaje.",
            }.get(locale, "Digite um comando ou mensagem."), "action": "empty"}

        with self._lock:
            config = self.config
            wake_word_pattern = self._wake_word_pattern()
            key = (session_id, request_id) if request_id else None
            previous = self._completed_replies.get(key) if key else None
            if previous:
                if previous[0] != text:
                    raise ValueError("Request identifier is already in use.")
                return previous[1]

        has_wake_word = wake_word_pattern.match(text)
        activated = not config.require_wake_word or has_wake_word
        if not activated:
            wake_word = config.wake_word
            return {
                "activated": False,
                "response": {
                    "en": f"Waiting for the wake word `{wake_word}`.",
                    "es": f"Esperando la palabra de activación `{wake_word}`.",
                }.get(locale, f"Aguardando a palavra-chave `{wake_word}`."),
                "action": "waiting",
            }

        cleaned = wake_word_pattern.sub("", text, count=1).strip(" ,:;-.!?") if has_wake_word else text
        if not cleaned:
            return {"activated": True, "response": {
                "en": "I'm listening.",
                "es": "Te escucho.",
            }.get(locale, "Estou ouvindo."), "action": "empty"}
        command_result = None if retry else run_local_command(
            cleaned,
            search_root=config.search_root,
            max_results=config.max_search_results,
            locale=locale,
        )

        if command_result and command_result.handled:
            self._event(command_result.action, "Comando processado.")
            return {
                "activated": True,
                "response": command_result.message,
                "action": command_result.action,
                "shutdown": command_result.should_shutdown,
                "sources": command_result.sources,
            }

        if config.ai_mode == "off":
            answer = {
                "en": "AI is off. Local commands still work. Open conversations require local or online AI.",
                "es": "La IA está desactivada. Puedes usar los comandos locales. Para conversar, activa la IA local o en línea.",
            }.get(locale, "O modo sem IA está ativo. Posso executar comandos locais reconhecidos, "
                         "mas conversas abertas exigem IA local ou online.")
            self._event("chat_off", "Solicitação recebida com a IA desligada.")
            return {"activated": True, "response": answer, "action": "chat_off"}

        with self._lock:
            previous = self._completed_replies.get(key) if key else None
            if previous:
                if previous[0] != text:
                    raise ValueError("Request identifier is already in use.")
                return previous[1]
            if session_id in self._active_sessions or not self._chat_slots.acquire(blocking=False):
                return {
                    "activated": True,
                    "response": {
                        "en": "I'm processing other requests. Try again in a moment.",
                        "es": "Estoy procesando otras solicitudes. Inténtalo de nuevo en unos instantes.",
                    }.get(locale, "Já estou processando outras solicitações. Tente novamente em alguns instantes."),
                    "action": "busy",
                }
            cancelled = threading.Event()
            self._active_sessions[session_id] = cancelled
            history = []
            if self.config is config:
                history = self._histories.setdefault(session_id, [])
                self._histories.move_to_end(session_id)
                if len(self._histories) > 16:
                    self._histories.popitem(last=False)
            previous_turns = list(history)

        def emit_chunk(chunk: str) -> None:
            if cancelled.is_set():
                raise ReplyCancelled
            on_chunk(chunk)

        try:
            if config.ai_mode == "online":
                client = OnlineAIClient(config.online_ai_url, config.online_ai_model, config.online_ai_key_env,
                                        locale=locale, response_style=config.response_style)
                answer = await client.chat(cleaned, previous_turns, on_chunk=emit_chunk if on_chunk else None)
                event_message = "Conversa respondida pela IA online."
            else:
                client = OllamaClient(config.ollama_url, config.ollama_model, locale=locale, response_style=config.response_style)
                answer = await client.chat(cleaned, previous_turns, on_chunk=emit_chunk if on_chunk else None)
                event_message = "Conversa respondida pela IA local."
            result = {"activated": True, "response": answer, "action": "chat", "context_messages": 0,
                      "reply_limited": bool(getattr(answer, "limited", False))}
            with self._lock:
                if cancelled.is_set():
                    raise ReplyCancelled
                if self._histories.get(session_id) is history:
                    history.extend((
                        {"role": "user", "content": cleaned},
                        {"role": "assistant", "content": answer[:8000]},
                    ))
                    del history[:-12]
                    result["context_messages"] = len(history)
                    if key:
                        cached = ({**result, "response": answer[:100_000], "reply_limited": True}
                                  if len(answer) > 100_000 else result)
                        self._completed_replies[key] = (text, cached)
                        if len(self._completed_replies) > 32:
                            self._completed_replies.popitem(last=False)
        except ReplyCancelled:
            return {"activated": True, "response": "", "action": "canceled"}
        except (BrokenPipeError, ConnectionResetError):
            raise
        except (OSError, ValueError, RecursionError):
            return {"activated": True, "response": {
                "en": "AI could not complete the reply. You can retry the request.",
                "es": "La IA no pudo completar la respuesta. Puedes reintentar la solicitud.",
            }.get(locale, "A IA não conseguiu concluir a resposta. Você pode reenviar a solicitação."),
                "action": "chat_error", "retryable": True}
        finally:
            with self._lock:
                del self._active_sessions[session_id]
                self._chat_slots.release()
        self._event("chat", event_message)
        return result

    def config_snapshot(self) -> LuckConfig:
        with self._lock:
            return LuckConfig(**asdict(self.config))

    def _wake_word_pattern(self) -> re.Pattern[str]:
        terms = [self.config.wake_word, *(self.config.wake_word_aliases or [])]
        terms = [term.strip() for term in terms if str(term).strip()]
        if not terms:
            return re.compile(r"^$", re.IGNORECASE)
        escaped = sorted((re.escape(term) for term in terms), key=len, reverse=True)
        return re.compile(rf"(?:{'|'.join(escaped)})(?=$|[\s,;:.!?])", re.IGNORECASE)

    def _event(self, event_type: str, message: str) -> None:
        with self._lock:
            self.events.append(
                {
                    "type": event_type,
                    "message": message,
                    "time": datetime.now().strftime("%H:%M:%S"),
                }
            )
            self.events = self.events[-100:]
