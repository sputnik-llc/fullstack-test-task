from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.data.columns import FILE_ITEM_COLUMNS, PIPELINE_COLUMNS, STORAGE_REF_COLUMNS
from src.dto.files import FileItem
from src.entities.stored_file import StoredFile


@dataclass(slots=True)
class StorageRef:
    """Узкая проекция для download/delete (включает stored_name)."""

    id: str
    stored_name: str
    original_name: str
    mime_type: str


@dataclass(slots=True)
class PipelineRow:
    """Проекция полей, нужных worker pipeline."""

    id: str
    title: str
    original_name: str
    stored_name: str
    mime_type: str
    size: int
    processing_status: str
    scan_status: str | None
    scan_details: str | None
    metadata_json: dict | None
    requires_attention: bool


def _row_to_file_item(row: Any) -> FileItem:
    return FileItem(
        id=row.id,
        title=row.title,
        original_name=row.original_name,
        mime_type=row.mime_type,
        size=row.size,
        processing_status=row.processing_status,
        scan_status=row.scan_status,
        scan_details=row.scan_details,
        metadata_json=row.metadata_json,
        requires_attention=row.requires_attention,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


async def list_file_items(*, session: AsyncSession) -> list[FileItem]:
    """Список файлов: только колонки FileItem, order by created_at desc."""
    result = await session.execute(
        select(*FILE_ITEM_COLUMNS).order_by(StoredFile.created_at.desc())
    )
    return [_row_to_file_item(row) for row in result.all()]


async def get_file_item(*, session: AsyncSession, file_id: str) -> FileItem | None:
    """Карточка файла по id (projection FileItem) или None."""
    result = await session.execute(
        select(*FILE_ITEM_COLUMNS).where(StoredFile.id == file_id)
    )
    row = result.first()
    if row is None:
        return None
    return _row_to_file_item(row)


async def get_storage_ref(*, session: AsyncSession, file_id: str) -> StorageRef | None:
    """Ссылка на объект storage для download/delete."""
    result = await session.execute(
        select(*STORAGE_REF_COLUMNS).where(StoredFile.id == file_id)
    )
    row = result.first()
    if row is None:
        return None
    return StorageRef(
        id=row.id,
        stored_name=row.stored_name,
        original_name=row.original_name,
        mime_type=row.mime_type,
    )


async def get_pipeline_row(*, session: AsyncSession, file_id: str) -> PipelineRow | None:
    """Строка pipeline-проекции для worker."""
    result = await session.execute(
        select(*PIPELINE_COLUMNS).where(StoredFile.id == file_id)
    )
    row = result.first()
    if row is None:
        return None
    return PipelineRow(
        id=row.id,
        title=row.title,
        original_name=row.original_name,
        stored_name=row.stored_name,
        mime_type=row.mime_type,
        size=row.size,
        processing_status=row.processing_status,
        scan_status=row.scan_status,
        scan_details=row.scan_details,
        metadata_json=row.metadata_json,
        requires_attention=row.requires_attention,
    )


async def insert_file(
    *,
    session: AsyncSession,
    file_id: str,
    title: str,
    original_name: str,
    stored_name: str,
    mime_type: str,
    size: int,
) -> FileItem:
    """Вставить запись files со статусом uploaded и вернуть FileItem."""
    entity = StoredFile(
        id=file_id,
        title=title,
        original_name=original_name,
        stored_name=stored_name,
        mime_type=mime_type,
        size=size,
        processing_status="uploaded",
        requires_attention=False,
    )
    session.add(entity)
    await session.flush()
    await session.refresh(entity)
    return FileItem(
        id=entity.id,
        title=entity.title,
        original_name=entity.original_name,
        mime_type=entity.mime_type,
        size=entity.size,
        processing_status=entity.processing_status,
        scan_status=entity.scan_status,
        scan_details=entity.scan_details,
        metadata_json=entity.metadata_json,
        requires_attention=entity.requires_attention,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


async def update_file_title(
    *,
    session: AsyncSession,
    file_id: str,
    title: str,
) -> FileItem | None:
    """Обновить title; вернуть FileItem или None если запись не найдена."""
    result = await session.execute(
        update(StoredFile)
        .where(StoredFile.id == file_id)
        .values(title=title, updated_at=datetime.now(timezone.utc))
        .returning(*FILE_ITEM_COLUMNS)
    )
    row = result.first()
    if row is None:
        return None
    return _row_to_file_item(row)


async def delete_file_row(*, session: AsyncSession, file_id: str) -> bool:
    """Удалить строку files; True если была удалена хотя бы одна запись."""
    result = await session.execute(delete(StoredFile).where(StoredFile.id == file_id))
    return (result.rowcount or 0) > 0


async def update_pipeline_fields(
    *,
    session: AsyncSession,
    file_id: str,
    **fields: Any,
) -> None:
    """Частично обновить поля pipeline (scan/metadata/status)."""
    if not fields:
        return
    fields["updated_at"] = datetime.now(timezone.utc)
    await session.execute(
        update(StoredFile).where(StoredFile.id == file_id).values(**fields)
    )
