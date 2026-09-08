import mimetypes
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert

from app.db.models import StoredFile
from app.domain.processing import ProcessingStatus
from app.repositories.files import FileRepository
from app.storage.local import LocalFileStorage


class FileService:
    def __init__(self, repository: FileRepository, storage: LocalFileStorage) -> None:
        self.repository = repository
        self.storage = storage

    async def list_files(self) -> list[StoredFile]:
        return await self.repository.list()

    async def get_file(self, file_id: str) -> StoredFile:
        file_item = await self.repository.get(file_id)
        if file_item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return file_item

    async def create_file(self, title: str, upload_file: UploadFile) -> StoredFile:
        content = await upload_file.read()
        if not content:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")

        file_id = str(uuid4())
        content_hash = sha256(content).hexdigest()
        suffix = Path(upload_file.filename or "").suffix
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
        async with self.repository.session_factory() as session:
            result = await session.execute(statement)
            file_item = result.scalar_one_or_none()
            if file_item is None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={"code": "file_already_exists", "message": "File already exists"},
                )

            try:
                self.storage.save_file(filename=content_hash, content=content)
            except BaseException:
                self.storage.delete(content_hash, missing_ok=True)
                raise
            # A failed commit acknowledgement does not mean the transaction was rolled back.
            await session.commit()
        return file_item

    async def update_file(self, file_id: str, title: str) -> StoredFile:
        async with self.repository.session_factory() as session:
            result = await session.execute(
                update(StoredFile)
                .where(StoredFile.id == file_id)
                .values(title=title)
                .returning(StoredFile)
            )
            file_item = result.scalar_one_or_none()
            if file_item is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
            await session.commit()
            return file_item

    async def delete_file(self, file_id: str) -> None:
        async with self.repository.session_factory() as session:
            file_item = await session.get(StoredFile, file_id)
            if not file_item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
            if self.storage.exists(file_item.content_hash):
                self.storage.delete(file_item.content_hash)
            await session.delete(file_item)
            await session.commit()

    async def get_file_path(self, file_id: str) -> tuple[StoredFile, Path]:
        file_item = await self.get_file(file_id)
        stored_path = self.storage.path(file_item.content_hash)
        if not self.storage.exists(file_item.content_hash):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
        return file_item, stored_path
