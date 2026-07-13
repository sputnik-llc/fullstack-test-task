import mimetypes
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import EmptyFile, FileNotFound, StoredFileMissing
from src.files.repository import FileRepository
from src.files.storage import FileStorage
from src.models import StoredFile


class FileService:
    def __init__(
        self,
        session: AsyncSession,
        repository: FileRepository,
        storage: FileStorage,
    ):
        self.session = session
        self.repository = repository
        self.storage = storage

    async def list_files(self) -> list[StoredFile]:
        return await self.repository.list_ordered()

    async def get_file(self, file_id: str) -> StoredFile:
        file_item = await self.repository.get(file_id)
        if file_item is None:
            raise FileNotFound()

        return file_item

    async def create_file(self, title: str, upload_file: UploadFile) -> StoredFile:
        content = await upload_file.read()
        if not content:
            raise EmptyFile()

        file_id = str(uuid4())
        suffix = Path(upload_file.filename or "").suffix
        stored_name = f"{file_id}{suffix}"

        self.storage.save(stored_name, content)

        file_item = StoredFile(
            id=file_id,
            title=title,
            original_name=upload_file.filename or stored_name,
            stored_name=stored_name,
            mime_type=(
                upload_file.content_type
                or mimetypes.guess_type(stored_name)[0]
                or "application/octet-stream"
            ),
            size=len(content),
            processing_status="uploaded",
        )

        try:
            self.repository.add(file_item)
            await self.session.commit()
            await self.session.refresh(file_item)
        except Exception:
            self.storage.delete(stored_name)
            raise

        return file_item

    async def update_file(self, file_id: str, title: str) -> StoredFile:
        file_item = await self.get_file(file_id)
        file_item.title = title
        await self.session.commit()
        await self.session.refresh(file_item)

        return file_item

    async def delete_file(self, file_id: str) -> None:
        file_item = await self.get_file(file_id)
        await self.repository.delete(file_item)
        await self.session.commit()
        self.storage.delete(file_item.stored_name)

    async def get_file_path(self, file_id: str) -> tuple[StoredFile, Path]:
        file_item = await self.get_file(file_id)

        try:
            stored_path = self.storage.get_path(file_item.stored_name)
        except FileNotFoundError as error:
            raise StoredFileMissing() from error

        return file_item, stored_path
