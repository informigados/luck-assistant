from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import threading
import wave
from pathlib import Path

from .config import DATA_DIR, LuckConfig
from .whisper_models import managed_model, model_status, prepare_model, remove_model

if sys.platform == "win32":
    import winsound
else:
    winsound = None


VOICE_DIR = DATA_DIR / "voices"
MAX_SPEAK_TEXT = 8000
_whisper_models: dict[str, object] = {}
_whisper_lock = threading.Lock()
_speech_lock = threading.Lock()
_voice_files_lock = threading.Lock()
_speech_process: subprocess.Popen | None = None
_speech_cancel = threading.Event()


def stop_speaking() -> None:
    _speech_cancel.set()
    process = _speech_process
    if process and process.poll() is None:
        try:
            process.terminate()
        except ProcessLookupError:
            pass


def voice_capabilities() -> dict[str, object]:
    windows_voices = _windows_voices()
    piper_voices = _piper_voices()
    return {
        "tts": {
            "browser": {"available": True},
            "windows": {"available": bool(windows_voices), "voices": windows_voices},
            "piper": {
                "available": bool(_piper_executable() and piper_voices),
                "engine_installed": bool(_piper_executable()),
                "voices": piper_voices,
            },
        },
        "stt": {
            "browser": {"available": True},
            "whisper": {"available": _whisper_available()},
        },
    }


def whisper_models_status():
    return {"available": _whisper_available(), "models": model_status()}


def update_whisper_model(model, action):
    if not _whisper_available():
        raise ValueError("Install the offline voice runtime before preparing a model.")
    if action == "prepare":
        prepare_model(model)
    elif action == "remove":
        if not _whisper_lock.acquire(blocking=False):
            raise ValueError("Wait for the current transcription to finish.")
        try:
            if isinstance(model, str):
                _whisper_models.pop(model, None)
            remove_model(model)
        finally:
            _whisper_lock.release()
    else:
        raise ValueError("Unknown Whisper model action.")
    return whisper_models_status()


def speak(config: LuckConfig, text: str) -> None:
    clean_text = " ".join(text.split()).strip()[:MAX_SPEAK_TEXT]
    if not clean_text:
        return
    if config.tts_provider == "windows":
        _speak_windows(clean_text, config.tts_voice, config.tts_rate)
        return
    if config.tts_provider == "piper":
        _speak_piper(clean_text, config.tts_voice)
        return
    raise ValueError("A fala pelo navegador deve ser executada no painel.")


def transcribe(config: LuckConfig, audio: bytes, suffix: str = ".webm", *, locale: str = "pt-BR") -> str:
    if config.stt_provider != "whisper":
        raise ValueError("O reconhecimento offline Whisper não está selecionado.")
    if not _whisper_available():
        raise ValueError(
            "O faster-whisper ainda não está instalado. Consulte as instruções de voz offline."
        )
    if not audio:
        raise ValueError("A gravação de áudio está vazia.")
    from faster_whisper import WhisperModel

    language = {"pt-BR": "pt", "en": "en", "es": "es"}.get(locale, "pt")
    hints = {
        "pt": "Que horas são? Qual é a data? Pesquisar na internet. Abrir pasta downloads.",
        "en": "What time is it? What is the date? Search the web. Open downloads.",
        "es": "¿Qué hora es? ¿Cuál es la fecha? Buscar en internet. Abrir Descargas.",
    }
    temporary_path = ""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temporary:
            temporary.write(audio)
            temporary_path = temporary.name
        with _whisper_lock:
            model = _whisper_models.get(config.stt_model)
            if model is None:
                _whisper_models.clear()
                local = managed_model(config.stt_model)
                if local is None:
                    from faster_whisper.utils import download_model
                    try:
                        local = download_model(config.stt_model, local_files_only=True, use_auth_token=False)
                    except (OSError, ValueError) as exc:
                        raise ValueError("Prepare this Whisper model in Preferences before recording.") from exc
                model = WhisperModel(str(local), device="cpu", compute_type="int8", local_files_only=True)
                _whisper_models[config.stt_model] = model
            segments, _ = model.transcribe(
                temporary_path,
                language=language,
                vad_filter=True,
                beam_size=5,
                initial_prompt=f"{config.wake_word}. {hints[language]}",
                condition_on_previous_text=False,
            )
            return " ".join(segment.text.strip() for segment in segments).strip()
    finally:
        if temporary_path:
            Path(temporary_path).unlink(missing_ok=True)


def install_voice_files(files: list[tuple[str, bytes]]) -> list[str]:
    if not files:
        raise ValueError("Selecione ao menos um arquivo de voz.")
    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    names: set[str] = set()
    validated: list[tuple[str, bytes]] = []
    for original_name, content in files:
        safe_name = Path(original_name).name
        suffix = Path(safe_name).suffix.casefold()
        if suffix not in {".onnx", ".json"}:
            raise ValueError("Pacotes Piper aceitam somente arquivos .onnx e .json.")
        if not safe_name or len(safe_name) > 180 or safe_name != safe_name.strip():
            raise ValueError("Nome de arquivo de voz inválido.")
        reserved = safe_name.split(".", 1)[0].rstrip().upper()
        if (
            safe_name != original_name
            or any(ord(char) < 32 or char in '\\/:*?"<>|' for char in safe_name)
            or safe_name.startswith(".")
            or reserved in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
            or (reserved[:3] in {"COM", "LPT"} and reserved[3:] in set("123456789¹²³"))
        ):
            raise ValueError("Nome de arquivo de voz inválido.")
        if not content or safe_name.casefold() in names:
            raise ValueError("Arquivo de voz vazio ou duplicado.")
        if suffix == ".json":
            try:
                metadata = json.loads(content.decode("utf-8"))
                if not isinstance(metadata, dict):
                    raise ValueError("Os metadados da voz devem ser um objeto JSON.")
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError(f"O arquivo {safe_name} não contém JSON válido.") from exc
        validated.append((safe_name, content))
        names.add(safe_name.casefold())
    with _voice_files_lock:
        if names.intersection(path.name.casefold() for path in VOICE_DIR.iterdir()):
            raise ValueError("Já existe um arquivo de voz com esse nome.")
        saved: list[Path] = []
        try:
            for safe_name, content in validated:
                path = VOICE_DIR / safe_name
                with path.open("xb") as handle:
                    saved.append(path)
                    handle.write(content)
        except OSError as exc:
            for path in saved:
                path.unlink(missing_ok=True)
            raise ValueError("Não consegui salvar o pacote de voz.") from exc
    return [path.name for path in saved]


def _windows_voices() -> list[dict[str, str]]:
    if winsound is None:
        return []
    try:
        import pythoncom
        from win32com.client import Dispatch
    except ImportError:
        return []
    pythoncom.CoInitialize()
    try:
        import locale
        speaker = Dispatch("SAPI.SpVoice")
        result = []
        for token in speaker.GetVoices():
            language = token.GetAttribute("Language").split(";")[0]
            result.append({"id": token.GetAttribute("Name"), "name": token.GetDescription(),
                           "language": locale.windows_locale.get(int(language, 16), language).replace("_", "-"),
                           "gender": token.GetAttribute("Gender")})
        return result
    except Exception:
        return []
    finally:
        token = None
        speaker = None
        pythoncom.CoUninitialize()


def _speak_windows(text: str, voice: str, rate: int) -> None:
    import time
    if winsound is None:
        raise ValueError("A voz nativa do Windows é indisponível neste sistema.")
    try:
        import pythoncom
        from win32com.client import Dispatch
    except ImportError as exc:
        raise ValueError("Instale a voz Windows pela opção Instalar do Luck.bat.") from exc
    with _speech_lock:
        _speech_cancel.clear()
        pythoncom.CoInitialize()
        speaker = None
        try:
            speaker = Dispatch("SAPI.SpVoice")
            tokens = list(speaker.GetVoices())
            selected = next((token for token in tokens if voice in {token.GetAttribute("Name"), token.GetDescription()}), None)
            if voice and selected is None:
                raise ValueError("A voz selecionada não está instalada no Windows.")
            if selected is None:
                selected = next((token for token in tokens if token.GetAttribute("Language").lower() == "416"), None)
            if selected is not None:
                speaker.Voice = selected
            speaker.Rate = max(-10, min(rate, 10))
            speaker.Speak(text, 17)  # Async, plain text (never interpret XML from a reply).
            deadline = time.monotonic() + 180
            while not speaker.WaitUntilDone(100):
                pythoncom.PumpWaitingMessages()
                if _speech_cancel.is_set() or time.monotonic() > deadline:
                    speaker.Speak("", 3)  # Async + purge queued speech.
                    break
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("Não consegui reproduzir a voz do Windows. Verifique o dispositivo de áudio.") from exc
        finally:
            selected = None
            tokens = []
            speaker = None
            pythoncom.CoUninitialize()


def _piper_voices() -> list[dict[str, str]]:
    if not VOICE_DIR.exists():
        return []
    voices = []
    with _voice_files_lock:
        models = [(model, _piper_metadata(model)) for model in sorted(VOICE_DIR.glob("*.onnx"))]
    for model, metadata in models:
        if not model.is_symlink() and metadata.is_file() and not metadata.is_symlink():
            voices.append({"id": model.stem, "name": model.stem, "language": "personalizada"})
    return voices


def _piper_metadata(model: Path) -> Path:
    standard = model.with_suffix(".onnx.json")
    return standard if standard.exists() else model.with_suffix(".json")


def _speak_piper(text: str, voice: str) -> None:
    global _speech_process
    executable = _piper_executable()
    if not voice:
        voices = _piper_voices()
        voice = voices[0]["id"] if voices else ""
    model = VOICE_DIR / f"{Path(voice).name}.onnx"
    metadata = _piper_metadata(model)
    if winsound is None or not executable:
        raise ValueError("A reprodução com Piper requer Windows e o mecanismo instalado.")
    if not model.is_file() or not metadata.is_file() or model.is_symlink() or metadata.is_symlink():
        raise ValueError("O pacote de voz Piper selecionado está incompleto.")
    temporary_path = ""
    with _speech_lock:
        _speech_cancel.clear()
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temporary:
                temporary_path = temporary.name
            with subprocess.Popen(
                [str(executable), "--model", str(model), "--config", str(metadata), "--output_file", temporary_path],
                stdin=subprocess.PIPE, text=True, encoding="utf-8",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            ) as process:
                _speech_process = process
                if _speech_cancel.is_set():
                    process.terminate()
                try:
                    process.communicate(input=text, timeout=120)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
                    raise
                if _speech_cancel.is_set():
                    return
                if process.returncode != 0:
                    raise ValueError("Não consegui sintetizar a voz com o Piper.")
            with wave.open(temporary_path, "rb") as audio:
                duration = audio.getnframes() / audio.getframerate()
            if not _speech_cancel.is_set():
                winsound.PlaySound(temporary_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                try:
                    _speech_cancel.wait(duration)
                finally:
                    winsound.PlaySound(None, 0)
        except (OSError, RuntimeError, EOFError, wave.Error, subprocess.SubprocessError) as exc:
            raise ValueError("Não consegui sintetizar a voz com o Piper.") from exc
        finally:
            _speech_process = None
            if temporary_path:
                Path(temporary_path).unlink(missing_ok=True)


def _piper_executable() -> Path | None:
    if winsound is None:
        return None
    bundled = DATA_DIR / "bin" / "piper.exe"
    if bundled.exists():
        return bundled
    found = shutil.which("piper")
    return Path(found) if found else None


def _whisper_available() -> bool:
    try:
        import faster_whisper  # noqa: F401
    except (ImportError, OSError):
        return False
    return True
