import mimetypes
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.config import STORAGE_DIR
from app.db.models import StoredFile
from app.db.session import async_session_maker
from app.domain.processing import ProcessingStatus

STORAGE_DIR.mkdir(parents=True, exist_ok=True)


async def list_files() -> list[StoredFile]:
    async with async_session_maker() as session:
        result = await session.execute(select(StoredFile).order_by(StoredFile.created_at.desc()))
        return list(result.scalars().all())


async def get_file(file_id: str) -> StoredFile:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return file_item


async def create_file(title: str, upload_file: UploadFile) -> StoredFile:
    content = await upload_file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")

    file_id = str(uuid4())
    content_hash = sha256(content).hexdigest()
    suffix = Path(upload_file.filename or "").suffix
    stored_path = STORAGE_DIR / content_hash
    statement = (
        insert(StoredFile)
        .values(
            id=file_id,
            title=title,
            original_name=upload_file.filename or file_id,
            content_hash=content_hash,
            mime_type=upload_file.content_type or mimetypes.guess_type(f"{file_id}{suffix}")[0] or "application/octet-stream",
            size=len(content),
            processing_status=ProcessingStatus.UPLOADED,
        )
        .on_conflict_do_nothing(index_elements=[StoredFile.content_hash])
        .returning(StoredFile)
    )
    async with async_session_maker() as session:
        result = await session.execute(statement)
        file_item = result.scalar_one_or_none()
        if file_item is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "file_already_exists", "message": "File already exists"},
            )

        try:
            stored_path.write_bytes(content)
        except BaseException:
            stored_path.unlink(missing_ok=True)
            raise
        # A failed commit acknowledgement does not mean the transaction was rolled back.
        await session.commit()
    return file_item


async def update_file(file_id: str, title: str) -> StoredFile:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        file_item.title = title
        await session.commit()
        await session.refresh(file_item)
        return file_item


async def delete_file(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        stored_path = STORAGE_DIR / file_item.content_hash
        if stored_path.exists():
            stored_path.unlink()
        await session.delete(file_item)
        await session.commit()


async def get_file_path(file_id: str) -> tuple[StoredFile, Path]:
    file_item = await get_file(file_id)
    stored_path = STORAGE_DIR / file_item.content_hash
    if not stored_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
    return file_item, stored_path
