from __future__ import annotations

import hashlib
import json
import ipaddress
import logging
import os
import re
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urlparse


ROOT_DIR = Path(__file__).resolve().parents[1]


def _data_directory() -> Path:
    override = os.environ.get("LUCK_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    if not getattr(sys, "frozen", False) and (ROOT_DIR / "Luck.bat").is_file():
        return ROOT_DIR / "data"
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Luck"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Luck"
    xdg = os.environ.get("XDG_DATA_HOME")
    return (Path(xdg) if xdg and Path(xdg).is_absolute() else Path.home() / ".local" / "share") / "luck"


DATA_DIR = _data_directory()
INSTANCE_ID = hashlib.sha256(os.path.normcase(str(DATA_DIR.resolve())).encode("utf-8")).hexdigest()
CONFIG_PATH = DATA_DIR / "config.json"
DEFAULT_WAKE_WORD_ALIASES = ["Luke", "Lucke", "Luque", "Look", "Lock", "Lack"]
DEFAULT_LOCALE = "en"
RESPONSE_STYLES = {"adaptive", "short", "medium", "detailed"}


@dataclass
class LuckConfig:
    wake_word: str = "Luck"
    require_wake_word: bool = True
    wake_word_aliases: list[str] = field(default_factory=lambda: [*DEFAULT_WAKE_WORD_ALIASES])
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "auto"
    ai_mode: str = "local"
    response_style: str = "adaptive"
    online_ai_url: str = "https://api.openai.com/v1"
    online_ai_model: str = "gpt-4.1-mini"
    online_ai_key_env: str = "LUCK_ONLINE_API_KEY"
    tts_provider: str = "browser"
    tts_voice: str = ""
    tts_rate: int = 0
    stt_provider: str = "browser"
    stt_model: str = "small"
    speak_replies: bool = True
    continuous_voice: bool = False
    search_root: str = str(Path.home())
    max_search_results: int = 25
    allow_shell_commands: bool = False


def load_config() -> LuckConfig:
    try:
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        config = LuckConfig()
        save_config(config)
        return config
    except (OSError, UnicodeError, json.JSONDecodeError):
        logging.getLogger("luck").warning("Não foi possível ler a configuração. Usando os padrões.")
        return LuckConfig()
    if not isinstance(raw, dict):
        logging.getLogger("luck").warning("A configuração salva deve ser um objeto JSON.")
        return LuckConfig()
    try:
        return validate_config(raw)
    except ValueError:
        valid = {}
        for key in asdict(LuckConfig()).keys() & raw.keys():
            try:
                validate_config({key: raw[key]})
            except ValueError:
                logging.getLogger("luck").warning("Preferência inválida ignorada: %s", key)
            else:
                valid[key] = raw[key]
        return validate_config(valid)


def save_config(config: LuckConfig) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=DATA_DIR, delete=False) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(f"{json.dumps(asdict(config), ensure_ascii=False, indent=2)}\n")
        os.replace(temporary_path, CONFIG_PATH)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def validate_config(values: dict[str, object]) -> LuckConfig:
    defaults = asdict(LuckConfig())
    merged = {**defaults, **{key: value for key, value in values.items() if key in defaults}}

    wake_word = str(merged["wake_word"]).strip()[:64]
    aliases = merged["wake_word_aliases"]
    if isinstance(aliases, str):
        aliases = _parse_aliases(aliases)
    if not isinstance(aliases, list):
        aliases = []
    clean_aliases: list[str] = []
    seen = {wake_word.casefold()}
    for item in aliases:
        alias = str(item).strip()[:64]
        if alias and alias.casefold() not in seen:
            clean_aliases.append(alias)
            seen.add(alias.casefold())
        if len(clean_aliases) >= 20:
            break

    ollama_url = str(merged["ollama_url"]).strip().rstrip("/")
    _validate_http_url(ollama_url, "A URL do Ollama")
    online_ai_url = str(merged["online_ai_url"]).strip().rstrip("/")
    _validate_http_url(online_ai_url, "A URL da IA online", require_secure=True)

    ai_mode = str(merged["ai_mode"]).strip().casefold()
    if ai_mode not in {"local", "online", "off"}:
        raise ValueError("O modo de IA deve ser local, online ou desligado.")
    response_style = str(merged["response_style"]).strip().casefold()
    if response_style not in RESPONSE_STYLES:
        raise ValueError("Invalid reply length preference.")

    tts_provider = str(merged["tts_provider"]).strip().casefold()
    if tts_provider not in {"browser", "windows", "piper"}:
        raise ValueError("O provedor de voz deve ser navegador, Windows ou Piper.")
    stt_provider = str(merged["stt_provider"]).strip().casefold()
    if stt_provider not in {"browser", "whisper"}:
        raise ValueError("O reconhecimento de voz deve usar navegador ou Whisper.")
    stt_model = str(merged["stt_model"]).strip().casefold()
    if stt_model not in {"tiny", "base", "small", "medium", "large-v3"}:
        raise ValueError("O modelo Whisper selecionado não é suportado.")
    try:
        tts_rate = int(merged["tts_rate"])
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("A velocidade da voz deve ser um número inteiro.") from exc

    online_key_env = str(merged["online_ai_key_env"]).strip()
    if not re.fullmatch(r"[A-Z_][A-Z0-9_]{0,55}_API_KEY", online_key_env):
        raise ValueError("O nome da variável da chave online deve terminar com _API_KEY.")

    search_root = Path(str(merged["search_root"])).expanduser()
    try:
        search_root = search_root.resolve()
        exists = search_root.is_dir()
    except (OSError, RuntimeError, ValueError):
        exists = False
    if not exists:
        raise ValueError("A pasta de busca local não existe ou não é uma pasta.")

    try:
        max_results = int(merged["max_search_results"])
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("A quantidade de resultados deve ser um número inteiro.") from exc

    return LuckConfig(
        wake_word=wake_word,
        require_wake_word=_as_bool(merged["require_wake_word"]),
        wake_word_aliases=clean_aliases,
        ollama_url=ollama_url,
        ollama_model=str(merged["ollama_model"]).strip()[:128] or "auto",
        ai_mode=ai_mode,
        response_style=response_style,
        online_ai_url=online_ai_url,
        online_ai_model=str(merged["online_ai_model"]).strip()[:128] or "gpt-4.1-mini",
        online_ai_key_env=online_key_env,
        tts_provider=tts_provider,
        tts_voice=str(merged["tts_voice"]).strip()[:256],
        tts_rate=max(-10, min(tts_rate, 10)),
        stt_provider=stt_provider,
        stt_model=stt_model,
        speak_replies=_as_bool(merged["speak_replies"]),
        continuous_voice=_as_bool(merged["continuous_voice"]),
        search_root=str(search_root),
        max_search_results=max(1, min(max_results, 100)),
        allow_shell_commands=False,
    )


def _parse_aliases(value: str) -> list[str]:
    aliases = []
    for item in value.replace("\n", ",").split(","):
        alias = item.strip()
        if alias:
            aliases.append(alias)
    return aliases


def _as_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().casefold() in {"1", "true", "yes", "sim", "on"}
    return bool(value)


def _validate_http_url(value: str, label: str, *, require_secure: bool = False) -> None:
    try:
        parsed_url = urlparse(value)
        port = parsed_url.port
    except ValueError as exc:
        raise ValueError(f"{label} é inválida.") from exc
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.hostname:
        raise ValueError(f"{label} deve começar com http:// ou https://.")
    if parsed_url.username is not None or parsed_url.password is not None or "?" in value or "#" in value:
        raise ValueError(f"{label} não pode conter credenciais, consulta ou fragmento.")
    if port == 0 or any(char.isspace() or ord(char) < 32 or char == "\\" for char in value):
        raise ValueError(f"{label} é inválida.")
    if require_secure and parsed_url.scheme == "http":
        try:
            loopback = ipaddress.ip_address(parsed_url.hostname).is_loopback
        except ValueError:
            loopback = parsed_url.hostname == "localhost"
        if not loopback:
            raise ValueError(f"{label} deve usar HTTPS fora deste computador.")
