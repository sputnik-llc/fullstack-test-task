import mimetypes
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.exceptions import EmptyFile, FileNotFound, StoredFileMissing
from src.models import StoredFile
from src.repositories.file import FileRepository
from src.storage import FileStorage


class FileService:
    """Business logic for files: upload, read, update, delete, download."""

    def __init__(self, session: AsyncSession, storage: FileStorage) -> None:
        self._session = session
        self._files = FileRepository(session)
        self._storage = storage

    async def list(self) -> list[StoredFile]:
        return await self._files.list_ordered()

    async def get(self, file_id: str) -> StoredFile:
        file_item = await self._files.get(file_id)
        if file_item is None:
            raise FileNotFound(file_id)
        return file_item

    async def create(self, title: str, upload_file: UploadFile) -> StoredFile:
        file_id = str(uuid4())
        suffix = Path(upload_file.filename or "").suffix
        stored_name = f"{file_id}{suffix}"
        size = await self._storage.save(upload_file, stored_name)
        if size == 0:
            await self._storage.delete(stored_name)
            raise EmptyFile()

        file_item = StoredFile(
            id=file_id,
            title=title,
            original_name=upload_file.filename or stored_name,
            stored_name=stored_name,
            mime_type=upload_file.content_type
            or mimetypes.guess_type(stored_name)[0]
            or "application/octet-stream",
            size=size,
            processing_status="uploaded",
        )
        self._files.add(file_item)
        await self._session.commit()
        await self._session.refresh(file_item)
        return file_item

    async def update(self, file_id: str, title: str) -> StoredFile:
        file_item = await self.get(file_id)
        file_item.title = title
        await self._session.commit()
        await self._session.refresh(file_item)
        return file_item

    async def delete(self, file_id: str) -> None:
        file_item = await self.get(file_id)
        await self._storage.delete(file_item.stored_name)
        await self._files.delete(file_item)
        await self._session.commit()

    async def resolve_download(self, file_id: str) -> tuple[StoredFile, Path]:
        file_item = await self.get(file_id)
        if not await self._storage.exists(file_item.stored_name):
            raise StoredFileMissing(file_id)
        return file_item, self._storage.path(file_item.stored_name)
