from __future__ import annotations

import logging
import re
from pathlib import Path
from uuid import uuid4

import anyio
from fastapi import UploadFile

from src.errors import EmptyUploadError, PayloadTooLargeError, StorageIOError
from src.settings import Settings, get_settings

logger = logging.getLogger(__name__)

_SAFE_SUFFIX = re.compile(r"^[A-Za-z0-9._-]{0,32}$")
_CHUNK = 1024 * 64


def ensure_storage_dir(*, settings: Settings | None = None) -> Path:
    """Создать каталог storage при необходимости и вернуть путь."""
    cfg = settings or get_settings()
    path = Path(cfg.storage_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _safe_suffix(filename: str | None) -> str:
    """Вернуть безопасное расширение или пустую строку."""
    suffix = Path(filename or "").suffix
    if not suffix or not _SAFE_SUFFIX.match(suffix):
        return ""
    return suffix[:32]


def sanitize_download_name(name: str) -> str:
    """Очистить имя файла для Content-Disposition."""
    cleaned = Path(name).name.replace("\\", "_").replace("/", "_")
    cleaned = "".join(ch for ch in cleaned if ch.isprintable() and ch not in "\r\n")
    return cleaned or "download.bin"


def build_stored_name(*, file_id: str, original_filename: str | None) -> str:
    """Собрать внутреннее имя объекта storage: {uuid}{suffix}."""
    return f"{file_id}{_safe_suffix(original_filename)}"


def resolve_under_storage(*, stored_name: str, settings: Settings | None = None) -> Path:
    """
    Резолвить путь внутри storage root с защитой от path traversal.

    Raises:
        StorageIOError: путь выходит за пределы storage root.
    """
    cfg = settings or get_settings()
    root = ensure_storage_dir(settings=cfg).resolve()
    candidate = (root / Path(stored_name).name).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise StorageIOError("path escapes storage root") from exc
    return candidate


async def save_upload_stream(
    *,
    upload_file: UploadFile,
    file_id: str,
    settings: Settings | None = None,
) -> tuple[str, int]:
    """
    Потоково записать upload на диск.

    Args:
        upload_file: FastAPI UploadFile.
        file_id: UUID для имени объекта.
        settings: лимит размера и путь storage.

    Returns:
        (stored_name, size_bytes)

    Raises:
        PayloadTooLargeError: превышен MAX_UPLOAD_BYTES.
        EmptyUploadError: размер 0.
        StorageIOError: ошибка записи.
    """
    cfg = settings or get_settings()
    ensure_storage_dir(settings=cfg)
    stored_name = build_stored_name(file_id=file_id, original_filename=upload_file.filename)
    path = resolve_under_storage(stored_name=stored_name, settings=cfg)
    size = 0
    try:
        async with await anyio.open_file(path, "wb") as out:
            while True:
                chunk = await upload_file.read(_CHUNK)
                if not chunk:
                    break
                size += len(chunk)
                if size > cfg.max_upload_bytes:
                    raise PayloadTooLargeError(
                        f"File exceeds max size of {cfg.max_upload_bytes} bytes"
                    )
                await out.write(chunk)
    except PayloadTooLargeError:
        await delete_stored(stored_name=stored_name, settings=cfg)
        raise
    except EmptyUploadError:
        raise
    except Exception as exc:
        await delete_stored(stored_name=stored_name, settings=cfg)
        logger.error(
            "save_upload_stream failed file_id=%s reason=%s action=unlink_partial",
            file_id,
            exc,
            exc_info=True,
        )
        raise StorageIOError("failed to store upload") from exc

    if size == 0:
        await delete_stored(stored_name=stored_name, settings=cfg)
        raise EmptyUploadError("File is empty")

    return stored_name, size


async def delete_stored(*, stored_name: str, settings: Settings | None = None) -> None:
    """Удалить объект storage; ошибки логируются и не пробрасываются."""
    try:
        path = resolve_under_storage(stored_name=stored_name, settings=settings)
        if path.exists():
            await anyio.Path(path).unlink()
    except Exception as exc:
        logger.warning(
            "delete_stored failed stored_name=%s reason=%s",
            stored_name,
            exc,
            exc_info=True,
        )


def new_file_id() -> str:
    """Сгенерировать UUID файла."""
    return str(uuid4())
