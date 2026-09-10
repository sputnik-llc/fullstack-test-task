import mimetypes
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select

from src.core.config import settings
from src.db.alert import Alert
from src.db.file import StoredFile
from src.db.session import async_session_factory
from src.domain.enums import ProcessingStatus
from src.storage.provider import get_storage


async def _iter_upload(upload_file: UploadFile, chunk_size: int) -> AsyncIterator[bytes]:
    """Режет загружаемый файл на чанки, не поднимая его целиком в память."""
    while chunk := await upload_file.read(chunk_size):
        yield chunk


async def list_files() -> list[StoredFile]:
    async with async_session_factory() as session:
        result = await session.execute(select(StoredFile).order_by(StoredFile.created_at.desc()))
        return list(result.scalars().all())


async def list_alerts() -> list[Alert]:
    async with async_session_factory() as session:
        result = await session.execute(select(Alert).order_by(Alert.created_at.desc()))
        return list(result.scalars().all())


async def get_file(file_id: str) -> StoredFile:
    async with async_session_factory() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return file_item


async def create_file(title: str, upload_file: UploadFile) -> StoredFile:
    storage = get_storage()

    file_id = str(uuid4())
    suffix = Path(upload_file.filename or "").suffix
    stored_name = f"{file_id}{suffix}"

    size = await storage.save(_iter_upload(upload_file, settings.upload_chunk_size), stored_name)
    if size == 0:
        await storage.delete(stored_name)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")

    file_item = StoredFile(
        id=file_id,
        title=title,
        original_name=upload_file.filename or stored_name,
        stored_name=stored_name,
        mime_type=upload_file.content_type or mimetypes.guess_type(stored_name)[0] or "application/octet-stream",
        size=size,
        processing_status=ProcessingStatus.UPLOADED,
    )
    try:
        async with async_session_factory() as session:
            session.add(file_item)
            await session.commit()
            await session.refresh(file_item)
    except BaseException:
        # Иначе на диске остался бы блоб, на который никто не ссылается.
        await storage.delete(stored_name)
        raise
    return file_item


async def update_file(file_id: str, title: str) -> StoredFile:
    async with async_session_factory() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        file_item.title = title
        await session.commit()
        await session.refresh(file_item)
        return file_item


async def delete_file(file_id: str) -> None:
    async with async_session_factory() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        stored_name = file_item.stored_name
        await session.delete(file_item)
        await session.commit()

    # Блоб удаляем только после успешного коммита: при откате транзакции
    # запись осталась бы в БД, а файл на диске уже пропал.
    await get_storage().delete(stored_name)


async def get_file_path(file_id: str) -> tuple[StoredFile, Path]:
    storage = get_storage()
    file_item = await get_file(file_id)
    if not storage.exists(file_item.stored_name):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
    return file_item, storage.resolve(file_item.stored_name)


async def create_alert(file_id: str, level: str, message: str) -> Alert:
    alert = Alert(file_id=file_id, level=level, message=message)
    async with async_session_factory() as session:
        session.add(alert)
        await session.commit()
        await session.refresh(alert)
        return alert
