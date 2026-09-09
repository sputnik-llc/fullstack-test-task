import mimetypes
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert

from app.db.models import StoredFile
from app.domain.errors import EmptyFile, FileAlreadyExists, FileNotFound, StoredFileMissing
from app.domain.pagination import MAX_PAGE_SIZE, FileCursor, FilePage
from app.domain.processing import ProcessingStatus
from app.repositories.files import FileRepository
from app.storage.s3 import FileStream, S3FileStorage


class FileService:
    def __init__(self, repository: FileRepository, storage: S3FileStorage) -> None:
        self.repository = repository
        self.storage = storage

    async def list_files(self, *, limit: int, cursor: FileCursor | None = None) -> FilePage:
        if not 1 <= limit <= MAX_PAGE_SIZE:
            raise ValueError(f"File page size must be between 1 and {MAX_PAGE_SIZE}")
        files = await self.repository.list(limit=limit + 1, cursor=cursor)
        items = files[:limit]
        next_cursor = None
        if len(files) > limit:
            last = items[-1]
            next_cursor = FileCursor(created_at=last.created_at, id=last.id)
        return FilePage(items=items, next_cursor=next_cursor)

    async def get_file(self, file_id: str) -> StoredFile:
        file_item = await self.repository.get(file_id)
        if file_item is None:
            raise FileNotFound(file_id)
        return file_item

    async def create_file(
        self, *, title: str, original_name: str | None, mime_type: str | None, content: bytes
    ) -> StoredFile:
        if not content:
            raise EmptyFile()

        file_id = str(uuid4())
        content_hash = sha256(content).hexdigest()
        suffix = Path(original_name or "").suffix
        # TODO: Вынести SQL и работу с сессией в репозиторий — сейчас слои смешаны.
        # Порядок INSERT → запись S3 → commit оставить под управлением сервиса.
        statement = (
            insert(StoredFile)
            .values(
                id=file_id,
                title=title,
                original_name=original_name or file_id,
                content_hash=content_hash,
                mime_type=mime_type
                or mimetypes.guess_type(f"{file_id}{suffix}")[0]
                or "application/octet-stream",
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
                raise FileAlreadyExists(content_hash)

            await self.storage.save_file(filename=content_hash, content=content)
            await session.commit()
        return file_item

    async def update_file(self, file_id: str, title: str) -> StoredFile:
        # TODO: Вынести UPDATE RETURNING и работу с сессией в репозиторий.
        async with self.repository.session_factory() as session:
            result = await session.execute(
                update(StoredFile)
                .where(StoredFile.id == file_id)
                .values(title=title)
                .returning(StoredFile)
            )
            file_item = result.scalar_one_or_none()
            if file_item is None:
                raise FileNotFound(file_id)
            await session.commit()
            return file_item

    async def delete_file(self, file_id: str) -> None:
        # TODO: Вынести чтение и удаление записи в репозиторий; в сервисе сохранить
        # порядок: commit удаления из БД → удаление объекта S3.
        async with self.repository.session_factory() as session:
            file_item = await session.get(StoredFile, file_id)
            if not file_item:
                raise FileNotFound(file_id)
            # Пока сначала коммитим удаление из БД: лучше мусорный файл в S3,
            # чем запись со ссылкой на уже удалённый файл.
            await session.delete(file_item)
            await session.commit()
        await self.storage.delete(file_item.content_hash)

    async def open_file(self, file_id: str) -> tuple[StoredFile, FileStream]:
        file_item = await self.get_file(file_id)
        try:
            stream = await self.storage.open_file(file_item.content_hash)
        except FileNotFoundError as error:
            raise StoredFileMissing(file_id) from error
        return file_item, stream
