import mimetypes
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import func, select

from src.config import STORAGE_DIR, settings
from src.database import async_session_maker
from src.exceptions import NotFoundError, ValidationError
from src.models import Alert, StoredFile
from src.schemas import AlertItem, FileItem, PaginatedResponse


async def list_files(page: int = 1, page_size: int = 20) -> PaginatedResponse:
    async with async_session_maker() as session:
        count_result = await session.execute(select(func.count()).select_from(StoredFile))
        total = count_result.scalar_one()

        result = await session.execute(
            select(StoredFile)
            .order_by(StoredFile.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = [FileItem.model_validate(f) for f in result.scalars().all()]

    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


async def list_alerts(page: int = 1, page_size: int = 20) -> PaginatedResponse:
    async with async_session_maker() as session:
        count_result = await session.execute(select(func.count()).select_from(Alert))
        total = count_result.scalar_one()

        result = await session.execute(
            select(Alert)
            .order_by(Alert.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = [AlertItem.model_validate(a) for a in result.scalars().all()]

    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


async def get_file(file_id: str) -> StoredFile:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            raise NotFoundError("File not found")
        return file_item


async def create_file(title: str, upload_file: UploadFile) -> StoredFile:
    content = await upload_file.read()
    if not content:
        raise ValidationError("File is empty")

    if len(content) > settings.max_upload_size:
        raise ValidationError(f"File exceeds maximum size of {settings.max_upload_size} bytes")

    file_id = str(uuid4())
    suffix = Path(upload_file.filename or "").suffix
    stored_name = f"{file_id}{suffix}"
    stored_path = STORAGE_DIR / stored_name

    file_item = StoredFile(
        id=file_id,
        title=title,
        original_name=upload_file.filename or stored_name,
        stored_name=stored_name,
        mime_type=upload_file.content_type or mimetypes.guess_type(stored_name)[0] or "application/octet-stream",
        size=len(content),
        processing_status="uploaded",
    )

    async with async_session_maker() as session:
        session.add(file_item)
        try:
            await session.commit()
            await session.refresh(file_item)
        except Exception:
            await session.rollback()
            raise

    stored_path.write_bytes(content)
    return file_item


async def update_file(file_id: str, title: str) -> StoredFile:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            raise NotFoundError("File not found")
        file_item.title = title
        await session.commit()
        await session.refresh(file_item)
        return file_item


async def delete_file(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            raise NotFoundError("File not found")
        stored_path = STORAGE_DIR / file_item.stored_name
        await session.delete(file_item)
        await session.commit()
        if stored_path.exists():
            stored_path.unlink()


def get_file_path(file_item: StoredFile) -> Path:
    stored_path = STORAGE_DIR / file_item.stored_name
    if not stored_path.exists():
        raise NotFoundError("Stored file not found")
    return stored_path
