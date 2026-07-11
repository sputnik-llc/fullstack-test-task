from __future__ import annotations

import logging
import mimetypes
from collections.abc import Callable
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.data import alerts as alerts_data
from src.data import files as files_data
from src.dto.alerts import AlertItem
from src.dto.files import FileItem
from src.errors import ResourceNotFoundError, ValidationDomainError
from src.settings import get_settings
from src.storage.local import (
    delete_stored,
    new_file_id,
    resolve_under_storage,
    sanitize_download_name,
    save_upload_stream,
)

logger = logging.getLogger(__name__)


def _normalize_title(title: str) -> str:
    """Нормализует title: trim и проверка длины."""
    cleaned = title.strip()
    if not cleaned:
        raise ValidationDomainError("title must not be empty")
    if len(cleaned) > 255:
        raise ValidationDomainError("title must be at most 255 characters")
    return cleaned


async def list_files(*, session: AsyncSession) -> list[FileItem]:
    """Вернуть список файлов для API (projection FileItem)."""
    return await files_data.list_file_items(session=session)


async def list_alerts(*, session: AsyncSession) -> list[AlertItem]:
    """Вернуть список алертов для API."""
    return await alerts_data.list_alert_items(session=session)


async def get_file(*, session: AsyncSession, file_id: str) -> FileItem:
    """
    Получить файл по id.

    Args:
        session: async SQLAlchemy-сессия.
        file_id: UUID файла.

    Raises:
        ResourceNotFoundError: файл не найден.
    """
    item = await files_data.get_file_item(session=session, file_id=file_id)
    if item is None:
        raise ResourceNotFoundError("File not found")
    return item


async def create_file(
    *,
    session: AsyncSession,
    title: str,
    upload_file: UploadFile,
    enqueue: Callable[..., None],
) -> FileItem:
    """
    Сохранить upload, создать запись files и поставить pipeline в очередь.

    Args:
        session: async SQLAlchemy-сессия.
        title: отображаемое название.
        upload_file: загружаемый файл.
        enqueue: callable(file_id=...) для постановки Celery-задачи.

    Returns:
        FileItem созданной записи.
    """
    normalized_title = _normalize_title(title)
    file_id = new_file_id()
    settings = get_settings()

    stored_name, size = await save_upload_stream(
        upload_file=upload_file,
        file_id=file_id,
        settings=settings,
    )
    original_name = Path(upload_file.filename or stored_name).name[:255]
    mime_type = (
        upload_file.content_type
        or mimetypes.guess_type(original_name)[0]
        or "application/octet-stream"
    )

    try:
        item = await files_data.insert_file(
            session=session,
            file_id=file_id,
            title=normalized_title,
            original_name=original_name,
            stored_name=stored_name,
            mime_type=mime_type,
            size=size,
        )
        await session.commit()
    except Exception:
        await session.rollback()
        await delete_stored(stored_name=stored_name, settings=settings)
        logger.error(
            "create_file db failed file_id=%s action=unlink_partial",
            file_id,
            exc_info=True,
        )
        raise

    try:
        enqueue(file_id=file_id)
    except Exception as exc:
        logger.error(
            "enqueue failed file_id=%s reason=%s action=keep_uploaded_row",
            file_id,
            exc,
            exc_info=True,
        )

    logger.info("upload accepted file_id=%s size=%s", file_id, size)
    return item


async def update_file(*, session: AsyncSession, file_id: str, title: str) -> FileItem:
    """
    Обновить title файла.

    Raises:
        ResourceNotFoundError: файл не найден.
        ValidationDomainError: некорректный title.
    """
    normalized_title = _normalize_title(title)
    item = await files_data.update_file_title(
        session=session,
        file_id=file_id,
        title=normalized_title,
    )
    if item is None:
        raise ResourceNotFoundError("File not found")
    await session.commit()
    return item


async def delete_file(*, session: AsyncSession, file_id: str) -> None:
    """
    Удалить файл с диска и запись в БД (alerts каскадом).

    Raises:
        ResourceNotFoundError: файл не найден.
    """
    ref = await files_data.get_storage_ref(session=session, file_id=file_id)
    if ref is None:
        raise ResourceNotFoundError("File not found")

    await delete_stored(stored_name=ref.stored_name)
    deleted = await files_data.delete_file_row(session=session, file_id=file_id)
    if not deleted:
        raise ResourceNotFoundError("File not found")
    await session.commit()
    logger.info("file deleted file_id=%s", file_id)


async def resolve_download(*, session: AsyncSession, file_id: str) -> tuple[Path, str, str]:
    """
    Подготовить путь, безопасное имя и MIME для скачивания.

    Returns:
        (path, download_filename, mime_type)

    Raises:
        ResourceNotFoundError: запись или объект на диске отсутствуют.
    """
    ref = await files_data.get_storage_ref(session=session, file_id=file_id)
    if ref is None:
        raise ResourceNotFoundError("File not found")
    path = resolve_under_storage(stored_name=ref.stored_name)
    if not path.exists():
        raise ResourceNotFoundError("Stored file not found")
    return path, sanitize_download_name(ref.original_name), ref.mime_type
