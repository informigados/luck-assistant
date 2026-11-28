"""Prepare pinned Whisper models in the Luck profile after a user request."""
from __future__ import annotations

import hashlib
import logging
import os
from pathlib import Path
import shutil
import stat
import tempfile
import threading

from .config import DATA_DIR


# Revisions and model.bin SHA-256 values published by Systran on Hugging Face.
MODELS = {
    "tiny": ("d90ca5fe260221311c53c58e660288d3deb8d356", 75538270, "dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1"),
    "base": ("ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66", 145217532, "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9"),
    "small": ("536b0662742c02347bc0e980a01041f333bce120", 483546902, "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671"),
    "medium": ("08e178d48790749d25932bbc082711ddcfdfbc4f", 1527906378, "9b45e1009dcc4ab601eff815b61d80e60ce3fd8c74c1a14f4a282258286b51ae"),
    "large-v3": ("edaa852ec7e145841d8ffdb056a99866b5f0a478", 3087284237, "69f74147e3334731bc3a76048724833325d2ec74642fb52620eda87352e3d4f1"),
}
_marker = ".luck-verified"
_lock = threading.Lock()
_active: str | None = None
_failed: str | None = None


def _require_model(model):
    if not isinstance(model, str) or model not in MODELS:
        raise ValueError("Unknown Whisper model.")


def _check_directory(path: Path):
    if path.exists() or path.is_symlink():
        details = path.lstat()
        if not stat.S_ISDIR(details.st_mode) or getattr(details, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Linked Whisper model directories are not supported.")


def model_path(model):
    _require_model(model)
    parent = DATA_DIR / "whisper-models"
    _check_directory(parent)
    target = parent / model
    _check_directory(target)
    return target


def managed_model(model):
    path = model_path(model)
    revision, size, _ = MODELS[model]
    try:
        if ((path / _marker).read_text(encoding="ascii") == revision
                and (path / "model.bin").stat().st_size == size
                and (path / "config.json").is_file() and (path / "tokenizer.json").is_file()):
            return path
    except (OSError, UnicodeError):
        pass
    return None


def model_status():
    with _lock:
        active, failed = _active, _failed
    models = []
    for name, (_, size, _) in MODELS.items():
        try:
            if managed_model(name):
                state = "ready"
            else:
                state = "incomplete" if model_path(name).exists() else "not_prepared"
        except ValueError:
            state = "blocked"
        if name == active:
            state = "preparing"
        elif name == failed:
            state = "failed"
        models.append({"name": name, "size": size, "state": state})
    return models


def prepare_model(model):
    global _active, _failed
    target = model_path(model)
    with _lock:
        if _active:
            raise ValueError("A Whisper model is already being prepared.")
        if managed_model(model):
            return
        if target.exists():
            raise ValueError("Remove the incomplete model before preparing it again.")
        _active, _failed = model, None
        try:
            threading.Thread(target=_download, args=(model, target), daemon=True).start()
        except RuntimeError:
            _active = None
            raise


def _download(model, target):
    global _active, _failed
    try:
        revision, size, checksum = MODELS[model]
        target.parent.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(target.parent).free < size + 64 * 1024 * 1024:
            raise OSError("Insufficient free space.")
        with tempfile.TemporaryDirectory(prefix=".prepare-", dir=target.parent) as temp:
            stage = Path(temp) / "model"
            _fetch_model(model, output_dir=str(stage), revision=revision, use_auth_token=False)
            with (stage / "model.bin").open("rb") as file:
                if os.fstat(file.fileno()).st_size != size or hashlib.file_digest(file, "sha256").hexdigest() != checksum:
                    raise ValueError("Whisper model integrity check failed.")
            if not (stage / "config.json").is_file() or not (stage / "tokenizer.json").is_file():
                raise ValueError("Whisper model files are incomplete.")
            (stage / _marker).write_text(revision, encoding="ascii")
            os.replace(stage, target)
    except Exception:
        logging.getLogger("luck").exception("Não foi possível preparar o modelo Whisper %s.", model)
        with _lock:
            _failed = model
    finally:
        with _lock:
            _active = None


def _fetch_model(model, **options):
    from faster_whisper.utils import download_model

    return download_model(model, **options)


def remove_model(model):
    global _failed
    target = model_path(model)
    with _lock:
        if model == _active:
            raise ValueError("Wait for the model preparation to finish.")
        if target.exists():
            shutil.rmtree(target)
        if _failed == model:
            _failed = None
