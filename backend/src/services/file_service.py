import mimetypes
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import EmptyFile, FileNotFound, StoredBlobMissing
from src.db.models import StoredFile
from src.domain.enums import ProcessingStatus
from src.storage.base import FileStorage

DEFAULT_MIME_TYPE = "application/octet-stream"

ProcessingDispatcher = Callable[[str], Awaitable[None]]


class FileService:
    def __init__(
        self,
        session: AsyncSession,
        storage: FileStorage,
        dispatch: ProcessingDispatcher,
    ) -> None:
        self._session = session
        self._storage = storage
        self._dispatch = dispatch

    async def list(self) -> list[StoredFile]:
        result = await self._session.execute(select(StoredFile).order_by(StoredFile.created_at.desc()))
        return list(result.scalars().all())

    async def get(self, file_id: str) -> StoredFile:
        file_item = await self._session.get(StoredFile, file_id)
        if file_item is None:
            raise FileNotFound
        return file_item

    async def upload(
        self,
        title: str,
        filename: str | None,
        content_type: str | None,
        chunks: AsyncIterator[bytes],
    ) -> StoredFile:
        file_id = str(uuid4())
        stored_name = f"{file_id}{Path(filename or '').suffix}"

        size = await self._storage.save(chunks, stored_name)
        if size == 0:
            await self._storage.delete(stored_name)
            raise EmptyFile

        file_item = StoredFile(
            id=file_id,
            title=title,
            original_name=filename or stored_name,
            stored_name=stored_name,
            mime_type=content_type or mimetypes.guess_type(stored_name)[0] or DEFAULT_MIME_TYPE,
            size=size,
            processing_status=ProcessingStatus.UPLOADED,
        )

        try:
            self._session.add(file_item)
            await self._session.commit()
            await self._session.refresh(file_item)
        except BaseException:
            await self._storage.delete(stored_name)
            raise

        await self._dispatch(file_item.id)
        return file_item

    async def rename(self, file_id: str, title: str) -> StoredFile:
        file_item = await self.get(file_id)
        file_item.title = title
        await self._session.commit()
        await self._session.refresh(file_item)
        return file_item

    async def delete(self, file_id: str) -> None:
        file_item = await self.get(file_id)
        stored_name = file_item.stored_name

        await self._session.delete(file_item)
        await self._session.commit()

        # Блоб удаляем после коммита: при откате транзакции запись осталась
        # бы в БД, а файл на диске уже пропал.
        await self._storage.delete(stored_name)

    async def get_download_target(self, file_id: str) -> tuple[StoredFile, Path]:
        file_item = await self.get(file_id)
        if not self._storage.exists(file_item.stored_name):
            raise StoredBlobMissing
        return file_item, self._storage.resolve(file_item.stored_name)
