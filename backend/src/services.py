import mimetypes
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.exceptions import EmptyFileUpload, FileNotFound, StoredFileMissing
from src.models import Alert, StoredFile
from src.repositories import AlertRepository, FileRepository


class StorageService:
    def __init__(self, storage_dir: Path) -> None:
        self._storage_dir = storage_dir
        self._storage_dir.mkdir(parents=True, exist_ok=True)

    def save(self, stored_name: str, content: bytes) -> None:
        (self._storage_dir / stored_name).write_bytes(content)

    def resolve(self, stored_name: str) -> Path:
        return self._storage_dir / stored_name

    def delete(self, stored_name: str) -> None:
        path = self._storage_dir / stored_name
        if path.exists():
            path.unlink()


class FileService:
    def __init__(
        self,
        session: AsyncSession,
        files: FileRepository,
        storage: StorageService,
    ) -> None:
        self._session = session
        self._files = files
        self._storage = storage

    async def list(self) -> list[StoredFile]:
        return await self._files.list()

    async def get(self, file_id: str) -> StoredFile:
        file = await self._files.get(file_id)
        if file is None:
            raise FileNotFound(file_id)
        return file

    async def create(self, title: str, upload_file: UploadFile) -> StoredFile:
        content = await upload_file.read()
        if not content:
            raise EmptyFileUpload()

        file_id = str(uuid4())
        suffix = Path(upload_file.filename or "").suffix
        stored_name = f"{file_id}{suffix}"
        self._storage.save(stored_name, content)

        file = StoredFile(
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
        self._files.add(file)
        await self._session.commit()
        await self._session.refresh(file)
        return file

    async def update(self, file_id: str, title: str) -> StoredFile:
        file = await self.get(file_id)
        file.title = title
        await self._session.commit()
        await self._session.refresh(file)
        return file

    async def delete(self, file_id: str) -> None:
        file = await self.get(file_id)
        self._storage.delete(file.stored_name)
        await self._files.delete(file)
        await self._session.commit()

    async def resolve_download(self, file_id: str) -> tuple[StoredFile, Path]:
        file = await self.get(file_id)
        path = self._storage.resolve(file.stored_name)
        if not path.exists():
            raise StoredFileMissing(file_id)
        return file, path


class AlertService:
    def __init__(self, session: AsyncSession, alerts: AlertRepository) -> None:
        self._session = session
        self._alerts = alerts

    async def list(self) -> list[Alert]:
        return await self._alerts.list()

    async def create(self, file_id: str, level: str, message: str) -> Alert:
        alert = Alert(file_id=file_id, level=level, message=message)
        self._alerts.add(alert)
        await self._session.commit()
        await self._session.refresh(alert)
        return alert
