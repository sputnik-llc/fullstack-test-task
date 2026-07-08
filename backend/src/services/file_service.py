"""File business logic: orchestration of repositories + storage + scanning.

Services are the only place transactions are committed. They raise domain
exceptions (``src.core.exceptions``); the API layer maps those to HTTP.
"""

from __future__ import annotations

import logging
import mimetypes
from collections.abc import Awaitable, Callable
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundError, StoredFileMissingError
from src.db.models import StoredFile
from src.repositories import file_repository as file_repo
from src.storage.local_storage import LocalStorage

log = logging.getLogger(__name__)
ScanEnqueuer = Callable[[str], Awaitable[None] | None]


async def list_files(session: AsyncSession) -> list[StoredFile]:
    return await file_repo.list_files(session)


async def _get_or_404(session: AsyncSession, file_id: str) -> StoredFile:
    file_item = await file_repo.get_by_id(session, file_id)
    if not file_item:
        raise NotFoundError("File not found")
    return file_item


async def get_file(session: AsyncSession, file_id: str) -> StoredFile:
    return await _get_or_404(session, file_id)


async def create_file(
    session: AsyncSession,
    storage: LocalStorage,
    *,
    title: str,
    upload_file: UploadFile,
    max_bytes: int,
    enqueue_scan: ScanEnqueuer,
) -> StoredFile:
    stored_name, size = await storage.save_upload(upload_file, max_bytes=max_bytes)

    original_name = upload_file.filename or stored_name
    mime_type = (
        upload_file.content_type
        or mimetypes.guess_type(stored_name)[0]
        or "application/octet-stream"
    )

    file_item = StoredFile(
        id=str(uuid4()),
        title=title,
        original_name=original_name,
        stored_name=stored_name,
        mime_type=mime_type,
        size=size,
        processing_status="uploaded",
    )
    await file_repo.add(session, file_item)
    await session.commit()
    await session.refresh(file_item)

    log.info("file %s uploaded (%d bytes), scheduling scan", file_item.id, size)
    enqueue_scan(file_item.id)
    return file_item


async def update_file(session: AsyncSession, file_id: str, title: str) -> StoredFile:
    file_item = await _get_or_404(session, file_id)
    file_item.title = title
    await session.commit()
    await session.refresh(file_item)
    return file_item


async def delete_file(session: AsyncSession, storage: LocalStorage, file_id: str) -> None:
    file_item = await _get_or_404(session, file_id)
    storage.delete(file_item.stored_name)
    await file_repo.delete(session, file_item)
    await session.commit()
    log.info("file %s deleted", file_id)


async def get_download(
    session: AsyncSession, storage: LocalStorage, file_id: str
) -> tuple[StoredFile, Path]:
    file_item = await _get_or_404(session, file_id)
    stored_path = storage.path_for(file_item.stored_name)
    if not stored_path.exists():
        raise StoredFileMissingError("Stored file not found")
    return file_item, stored_path
