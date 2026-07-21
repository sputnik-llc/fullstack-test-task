import mimetypes
import shutil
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

    def save_stream(self, stored_name: str, upload_file: UploadFile) -> int:
        dest = self._storage_dir / stored_name
        with dest.open("wb") as out:
            shutil.copyfileobj(upload_file.file, out)
        return dest.stat().st_size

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
        file_id = str(uuid4())
        suffix = Path(upload_file.filename or "").suffix
        stored_name = f"{file_id}{suffix}"
        size = self._storage.save_stream(stored_name, upload_file)
        if size == 0:
            self._storage.delete(stored_name)
            raise EmptyFileUpload()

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
            size=size,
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


class ProcessingService:
    def __init__(
        self,
        session: AsyncSession,
        files: FileRepository,
        storage: StorageService,
        alerts: AlertService,
    ) -> None:
        self._session = session
        self._files = files
        self._storage = storage
        self._alerts = alerts

    async def scan(self, file_id: str) -> bool:
        file = await self._files.get(file_id)
        if file is None:
            return False

        file.processing_status = "processing"
        reasons: list[str] = []
        extension = Path(file.original_name).suffix.lower()

        if extension in {".exe", ".bat", ".cmd", ".sh", ".js"}:
            reasons.append(f"suspicious extension {extension}")

        if file.size > 10 * 1024 * 1024:
            reasons.append("file is larger than 10 MB")

        if extension == ".pdf" and file.mime_type not in {"application/pdf", "application/octet-stream"}:
            reasons.append("pdf extension does not match mime type")

        file.scan_status = "suspicious" if reasons else "clean"
        file.scan_details = ", ".join(reasons) if reasons else "no threats found"
        file.requires_attention = bool(reasons)
        await self._session.commit()
        return True

    async def extract_metadata(self, file_id: str) -> bool:
        file = await self._files.get(file_id)
        if file is None:
            return False

        stored_path = self._storage.resolve(file.stored_name)
        if not stored_path.exists():
            file.processing_status = "failed"
            file.scan_status = file.scan_status or "failed"
            file.scan_details = "stored file not found during metadata extraction"
            await self._session.commit()
            return True

        metadata = {
            "extension": Path(file.original_name).suffix.lower(),
            "size_bytes": file.size,
            "mime_type": file.mime_type,
        }

        if file.mime_type.startswith("text/"):
            content = stored_path.read_text(encoding="utf-8", errors="ignore")
            metadata["line_count"] = len(content.splitlines())
            metadata["char_count"] = len(content)
        elif file.mime_type == "application/pdf":
            content = stored_path.read_bytes()
            metadata["approx_page_count"] = max(content.count(b"/Type /Page"), 1)

        file.metadata_json = metadata
        file.processing_status = "processed"
        await self._session.commit()
        return True

    async def send_alert(self, file_id: str) -> None:
        file = await self._files.get(file_id)
        if file is None:
            return

        if file.processing_status == "failed":
            await self._alerts.create(file_id, "critical", "File processing failed")
        elif file.requires_attention:
            await self._alerts.create(file_id, "warning", f"File requires attention: {file.scan_details}")
        else:
            await self._alerts.create(file_id, "info", "File processed successfully")
