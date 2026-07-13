import logging
import mimetypes
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import EmptyFile, FileNotFound, StoredFileMissing
from src.files.repository import FileRepository
from src.files.storage import FileStorage
from src.models import StoredFile

logger = logging.getLogger(__name__)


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
        file_id = str(uuid4())
        suffix = Path(upload_file.filename or "").suffix
        stored_name = f"{file_id}{suffix}"

        temp_path, size = await self.storage.save_temp(upload_file)
        if size == 0:
            await self.storage.cleanup_temp(temp_path)
            raise EmptyFile()

        try:
            await self.storage.promote(temp_path, stored_name)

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
                size=size,
                processing_status="uploaded",
            )
            self.repository.add(file_item)
            await self.session.commit()
            await self.session.refresh(file_item)
        except Exception:
            await self.storage.cleanup_temp(temp_path)
            await self.storage.delete(stored_name)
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

        try:
            await self.storage.delete(file_item.stored_name)
        except OSError:
            logger.exception("Could not delete stored file %s", file_item.stored_name)

    async def get_file_path(self, file_id: str) -> tuple[StoredFile, Path]:
        file_item = await self.get_file(file_id)

        try:
            stored_path = await self.storage.get_path(file_item.stored_name)
        except FileNotFoundError as error:
            raise StoredFileMissing() from error

        return file_item, stored_path
