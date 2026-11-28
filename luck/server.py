from __future__ import annotations

import asyncio
import email.policy
import json
import logging
import logging.handlers
import mimetypes
import os
import re
import socket
import sys
import threading
import time
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import updater
from .ai_client import OnlineAIClient
from .assistant import LuckAssistant
from .config import DATA_DIR, DEFAULT_LOCALE, INSTANCE_ID, validate_config
from .file_search import search_files
from .ollama_client import OllamaClient
from .reminders import list_reminders, notification_preference, set_notification_preference, update_reminders
from .search import search_web
from .voice import (install_voice_files, speak, stop_speaking, transcribe, update_whisper_model,
                    voice_capabilities, whisper_models_status)


HOST = "127.0.0.1"
PORT = int(os.environ.get("LUCK_PORT", "8765"))
WEB_DIR = Path(__file__).resolve().parent / "web"
SUPPORTED_LOCALES = {"pt-BR", "en", "es"}
MAX_JSON_BODY = 1024 * 1024
MAX_AUDIO_BODY = 25 * 1024 * 1024
MAX_VOICE_UPLOAD = 256 * 1024 * 1024
http_server: LuckHTTPServer | None = None
logger = logging.getLogger("luck")


def _configure_logging() -> None:
    if logger.handlers:
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(
        DATA_DIR / "luck.log",
        maxBytes=512 * 1024,
        backupCount=2,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)


class LuckHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address: tuple[str, int]) -> None:
        super().__init__(server_address, LuckHandler)
        self.assistant = LuckAssistant()
        self.expensive_requests = {path: threading.Lock() for path in (
            "/api/voice/transcribe", "/api/voice/import", "/api/ai/online/test",
        )}


class LuckHandler(BaseHTTPRequestHandler):
    server_version = "LuckHTTP/1.0"
    timeout = 15

    def _allowed_hosts(self) -> set[str]:
        port = self.server.server_port
        if port == 80:
            return {HOST, "localhost", f"{HOST}:80", "localhost:80"}
        return {f"{HOST}:{port}", f"localhost:{port}"}

    def _check_host(self) -> bool:
        hosts = self.headers.get_all("Host", [])
        if len(hosts) == 1 and hosts[0].lower() in self._allowed_hosts():
            return True
        self._send_error(HTTPStatus.FORBIDDEN, "Endereço local inválido.")
        return False

    def do_GET(self) -> None:
        if not self._check_host():
            return
        path = self.path.partition("?")[0]
        if path == "/api/health":
            self._send_json({
                "application": "luck-assistente", "running": True,
                "instance": INSTANCE_ID, "pid": os.getpid(),
            })
            return
        if path == "/":
            self._send_file(WEB_DIR / "index.html")
            return
        if path == "/api/status":
            self._send_json(self.server.assistant.status())
            return
        if path == "/api/update/status":
            self._send_json(updater.status())
            return
        if path == "/api/voice/capabilities":
            self._send_json(voice_capabilities())
            return
        if path.startswith("/static/"):
            relative = unquote(path.removeprefix("/static/"))
            self._send_file(WEB_DIR / relative)
            return
        self._send_error(HTTPStatus.NOT_FOUND, "Rota não encontrada.")

    def do_OPTIONS(self) -> None:
        if not self._check_host():
            return
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Allow", "GET, POST, OPTIONS")
        self._send_security_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self) -> None:
        if not self._check_host():
            return
        if not self._is_allowed_post():
            self._send_error(HTTPStatus.FORBIDDEN, "Requisição bloqueada.")
            return

        path, _, query = self.path.partition("?")
        allowed_paths = {
            "/api/message",
            "/api/message/stream",
            "/api/config",
            "/api/conversation/reset",
            "/api/conversation/resume",
            "/api/conversation/cancel",
            "/api/ai/local/models",
            "/api/ai/online/test",
            "/api/search/web",
            "/api/search/files",
            "/api/reminders",
            "/api/update/check",
            "/api/update/install",
            "/api/shutdown",
            "/api/voice/speak",
            "/api/voice/stop",
            "/api/voice/transcribe",
            "/api/voice/import",
            "/api/voice/models",
        }
        if path not in allowed_paths:
            self._send_error(HTTPStatus.NOT_FOUND, "Rota não encontrada.")
            return

        gate = self.server.expensive_requests.get(path)
        if gate is not None and not gate.acquire(blocking=False):
            self._send_error(HTTPStatus.TOO_MANY_REQUESTS, "A operação já está em andamento. Tente novamente em instantes.")
            return
        try:
            self._handle_post(path, query)
        finally:
            if gate is not None:
                gate.release()

    def _handle_post(self, path: str, query: str) -> None:
        try:
            if path == "/api/voice/stop":
                if self._read_body(MAX_JSON_BODY) is None:
                    return
                stop_speaking()
                self._send_json({"ok": True})
                return
            if path == "/api/voice/transcribe":
                audio = self._read_body(MAX_AUDIO_BODY)
                if audio is None:
                    return
                content_type = self.headers.get_content_type()
                suffix = ".wav" if content_type in {"audio/wav", "audio/x-wav"} else ".webm"
                locale = parse_qs(query).get("locale", [DEFAULT_LOCALE])[0]
                if locale not in SUPPORTED_LOCALES:
                    raise ValueError("Idioma não reconhecido.")
                text = transcribe(self.server.assistant.config_snapshot(), audio, suffix, locale=locale)
                self._send_json({"ok": True, "text": text})
                return

            if path == "/api/voice/import":
                files = self._read_multipart_files()
                if files is None:
                    return
                saved = install_voice_files(files)
                self._send_json({"ok": True, "saved": saved, "capabilities": voice_capabilities()})
                return

            payload = self._read_json()
            if payload is None:
                return
            if path == "/api/voice/models":
                action = payload.get("action", "status")
                self._send_json(whisper_models_status() if action == "status"
                                else update_whisper_model(payload.get("model"), action))
                return
            if path == "/api/reminders":
                action = payload.get("action")
                if action == "notifications":
                    set_notification_preference(payload.get("enabled"))
                self._send_json({"reminders": list_reminders() if action in ("list", "notifications")
                                 else update_reminders(payload), "notifications": notification_preference()})
                return
            if path in {"/api/search/web", "/api/search/files"}:
                query_text = payload.get("query")
                if not isinstance(query_text, str) or not 1 <= len(query_text.strip()) <= 500:
                    raise ValueError("Enter a search term up to 500 characters.")
                if path == "/api/search/web":
                    provider = payload.get("provider", "auto")
                    period = payload.get("period")
                    language = payload.get("locale", DEFAULT_LOCALE)
                    if (not isinstance(provider, str) or (period is not None and not isinstance(period, str))
                            or not isinstance(language, str) or language not in SUPPORTED_LOCALES):
                        raise ValueError("Invalid search settings.")
                    self._send_json(search_web(query_text.strip(), locale=language, period=period, provider=provider))
                else:
                    options = {key: payload.get(key, default) for key, default in
                               (("folder", ""), ("extension", ""), ("mode", "name"))}
                    if any(not isinstance(value, str) or len(value) > 500 for value in options.values()):
                        raise ValueError("Invalid file search filters.")
                    config = self.server.assistant.config_snapshot()
                    self._send_json(search_files(Path(config.search_root), query_text, limit=config.max_search_results, **options))
                return
            if path == "/api/update/check":
                self._send_json(updater.check())
                return
            if path == "/api/update/install":
                version = payload.get("version")
                if not isinstance(version, str) or not re.fullmatch(updater.VERSION_PATTERN, version):
                    raise ValueError("Select a valid update version.")
                updater.install(version)
                self._send_json({"ok": True})
                return

            if path == "/api/ai/local/models":
                config = self.server.assistant.config_snapshot()
                names = OllamaClient(config.ollama_url).installed_models()
                self._send_json({"connected": names is not None, "models": (names or [])[:100]})
                return
            if path == "/api/ai/online/test":
                config = self.server.assistant.config_snapshot()
                if config.ai_mode != "online":
                    raise ValueError("Selecione e salve o modo de IA online antes de testar.")
                client = OnlineAIClient(config.online_ai_url, config.online_ai_model, config.online_ai_key_env)
                self._send_json({"status": client.check_connection()})
                return

            if path in {"/api/message", "/api/message/stream", "/api/conversation/reset",
                        "/api/conversation/resume", "/api/conversation/cancel"}:
                session_id = payload.get("session_id", "legacy")
                if not isinstance(session_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", session_id):
                    raise ValueError("Identificador da conversa inválido.")
                if path == "/api/conversation/reset":
                    self.server.assistant.reset_conversation(session_id)
                    self._send_json({"ok": True})
                    return
                if path == "/api/conversation/resume":
                    self.server.assistant.resume_conversation(session_id, payload.get("messages"))
                    self._send_json({"ok": True})
                    return
                if path == "/api/conversation/cancel":
                    self.server.assistant.cancel_reply(session_id)
                    self._send_json({"ok": True})
                    return

            if path in {"/api/message", "/api/message/stream", "/api/voice/speak"}:
                message = payload.get("text", "")
                if not isinstance(message, str):
                    raise ValueError("O campo text deve conter texto.")
                if len(message.strip()) > 8000:
                    raise ValueError("A mensagem deve ter no máximo 8000 caracteres.")
                locale = payload.get("locale", DEFAULT_LOCALE)
                if not isinstance(locale, str) or locale not in SUPPORTED_LOCALES:
                    raise ValueError("Idioma não reconhecido.")

            if path == "/api/message/stream":
                request_id = payload.get("request_id")
                retry = payload.get("retry", False)
                if (type(retry) is not bool or (retry and not request_id)
                        or (request_id is not None and (not isinstance(request_id, str)
                            or not re.fullmatch(r"[a-f0-9-]{36}", request_id)))):
                    raise ValueError("Invalid request identifier.")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self._send_security_headers()
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                def emit(payload):
                    self.wfile.write((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
                    self.wfile.flush()
                try:
                    result = asyncio.run(self.server.assistant.handle_message(
                        message, on_chunk=lambda chunk: emit({"chunk": chunk}), locale=locale, session_id=session_id,
                        request_id=request_id, retry=retry,
                    ))
                    emit({"result": result})
                    if result.get("shutdown"):
                        _request_shutdown()
                except (BrokenPipeError, ConnectionResetError):
                    return
                except Exception:
                    logger.exception("Falha durante resposta em fluxo")
                    try:
                        emit({"error": "Não consegui concluir a resposta. Tente novamente."})
                    except OSError:
                        return
                return

            if path == "/api/message":
                result = asyncio.run(self.server.assistant.handle_message(message, locale=locale, session_id=session_id))
                self._send_json(result)
                if result.get("shutdown"):
                    _request_shutdown()
                return

            if path == "/api/config":
                updated = self.server.assistant.update_config(payload)
                self._send_json({"ok": True, "config": updated})
                return

            if path == "/api/voice/speak":
                voice_config = self.server.assistant.config_snapshot()
                values = asdict(voice_config)
                for key in ("tts_provider", "tts_voice", "tts_rate"):
                    if key in payload:
                        values[key] = payload[key]
                speak(validate_config(values), message)
                self._send_json({"ok": True})
                return

            self._send_json({"ok": True, "message": "Luck será encerrado."})
            _request_shutdown()
        except (BrokenPipeError, ConnectionResetError):
            return
        except ValueError as exc:
            self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception:
            logger.exception("Falha ao processar %s", path)
            self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, "Ocorreu um erro interno no Luck.")

    def log_message(self, format: str, *args: object) -> None:
        return

    def _is_allowed_post(self) -> bool:
        if self.headers.get("X-Requested-With") != "LuckFrontend":
            return False

        allowed_origins = {f"http://{host}" for host in self._allowed_hosts()}
        origins = self.headers.get_all("Origin", [])
        if origins and (len(origins) != 1 or origins[0] not in allowed_origins):
            return False

        referer = self.headers.get("Referer")
        if referer:
            try:
                parsed = urlparse(referer)
            except ValueError:
                return False
            if f"{parsed.scheme}://{parsed.netloc}" not in allowed_origins:
                return False

        return True

    def _read_json(self) -> dict[str, object] | None:
        raw = self._read_body(MAX_JSON_BODY)
        if raw is None:
            return None
        if not raw:
            return {}
        try:
            payload = json.loads(raw.decode("utf-8"))
            json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except (ValueError, RecursionError):
            self._send_error(HTTPStatus.BAD_REQUEST, "O corpo da requisição deve conter JSON válido.")
            return None
        if not isinstance(payload, dict):
            self._send_error(HTTPStatus.BAD_REQUEST, "O corpo JSON deve ser um objeto.")
            return None
        return payload

    def _read_body(self, limit: int) -> bytes | None:
        lengths = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") is not None or len(lengths) > 1:
            self._send_error(HTTPStatus.BAD_REQUEST, "Formato do corpo da requisição inválido.")
            return None
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_error(HTTPStatus.BAD_REQUEST, "Cabeçalho Content-Length inválido.")
            return None
        if length < 0:
            self._send_error(HTTPStatus.BAD_REQUEST, "Cabeçalho Content-Length inválido.")
            return None
        if length == 0:
            return b""
        if length > limit:
            self._send_error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Corpo da requisição muito grande.")
            return None
        body = bytearray()
        deadline = time.monotonic() + 45
        try:
            while len(body) < length:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError
                self.connection.settimeout(min(remaining, self.timeout))
                chunk = self.rfile.read1(min(length - len(body), 128 * 1024))
                if not chunk:
                    break
                body.extend(chunk)
        except TimeoutError:
            self._send_error(HTTPStatus.REQUEST_TIMEOUT, "Tempo esgotado ao receber a requisição.")
            return None
        finally:
            self.connection.settimeout(self.timeout)
        if len(body) != length:
            self._send_error(HTTPStatus.BAD_REQUEST, "Corpo da requisição incompleto.")
            return None
        return bytes(body)

    def _read_multipart_files(self) -> list[tuple[str, bytes]] | None:
        if self.headers.get_content_type() != "multipart/form-data":
            self._send_error(HTTPStatus.BAD_REQUEST, "O envio de voz deve usar multipart/form-data.")
            return None
        body = self._read_body(MAX_VOICE_UPLOAD)
        if body is None:
            return None
        content_type = self.headers.get("Content-Type", "")
        message = BytesParser(policy=email.policy.default).parsebytes(
            f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin-1") + body
        )
        files: list[tuple[str, bytes]] = []
        if message.defects or not message.is_multipart():
            self._send_error(HTTPStatus.BAD_REQUEST, "Pacote de voz inválido.")
            return None
        for part in message.iter_parts():
            filename = part.get_filename()
            if filename:
                files.append((filename, part.get_payload(decode=True) or b""))
        return files

    def _send_json(self, payload: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False, default=_json_default).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self._send_security_headers()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path) -> None:
        try:
            web_root = WEB_DIR.resolve()
            relative = path.relative_to(web_root)
            if ".." in relative.parts:
                raise ValueError
            candidate = web_root / relative
            if candidate.is_symlink():
                self._send_error(HTTPStatus.FORBIDDEN, "Arquivo bloqueado.")
                return
            path = path.resolve()
            path.relative_to(web_root)
        except (OSError, RuntimeError, ValueError):
            self._send_error(HTTPStatus.FORBIDDEN, "Arquivo bloqueado.")
            return

        if not path.exists() or not path.is_file():
            self._send_error(HTTPStatus.NOT_FOUND, "Arquivo não encontrado.")
            return

        body = path.read_bytes()
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        cache_control = "no-cache"
        self.send_header("Cache-Control", cache_control)
        self._send_security_headers()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: HTTPStatus, message: str) -> None:
        self._send_json({"ok": False, "error": message}, status)

    def _send_security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), geolocation=(), microphone=(self)")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; "
            "form-action 'self'; img-src 'self' data:; script-src 'self'; style-src 'self'",
        )


def _json_default(value: object) -> object:
    if hasattr(value, "__dataclass_fields__"):
        return value.__dict__
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _request_shutdown() -> None:
    if http_server is not None:
        threading.Thread(target=http_server.shutdown, daemon=True).start()


def _ensure_port_available() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        if probe.connect_ex((HOST, PORT)) == 0:
            raise SystemExit(
                f"A porta {PORT} já está em uso. Se o Luck já estiver aberto, acesse http://{HOST}:{PORT}."
            )


def main() -> None:
    global http_server

    _configure_logging()
    _ensure_port_available()
    server = LuckHTTPServer((HOST, PORT))
    http_server = server
    logger.info("Luck iniciado em http://%s:%s", HOST, PORT)
    if sys.stdout is not None:
        print(f"Luck ativo em http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    finally:
        server.server_close()
        http_server = None
        logger.info("Luck encerrado.")


if __name__ == "__main__":
    main()
