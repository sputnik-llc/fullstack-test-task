from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Alert, StoredFile
from src.repositories.alert import AlertRepository
from src.repositories.file import FileRepository
from src.storage import FileStorage

SUSPICIOUS_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".js"}
MAX_SIZE_BYTES = 10 * 1024 * 1024


class ProcessingService:
    """Background pipeline: scan -> metadata -> alert.

    The whole pipeline runs in a single task, over a single session, with the
    record fetched once and reused across all three steps. Commits preserve the
    observable status transitions (processing -> processed/failed).
    """

    def __init__(self, session: AsyncSession, storage: FileStorage) -> None:
        self._session = session
        self._files = FileRepository(session)
        self._alerts = AlertRepository(session)
        self._storage = storage

    async def process(self, file_id: str) -> None:
        file_item = await self._files.get(file_id)
        if file_item is None:
            return

        self._scan(file_item)
        await self._session.commit()

        await self._extract_metadata(file_item)
        await self._session.commit()

        self._create_alert(file_item)
        await self._session.commit()

    def _scan(self, file_item: StoredFile) -> None:
        file_item.processing_status = "processing"
        reasons: list[str] = []
        extension = Path(file_item.original_name).suffix.lower()

        if extension in SUSPICIOUS_EXTENSIONS:
            reasons.append(f"suspicious extension {extension}")

        if file_item.size > MAX_SIZE_BYTES:
            reasons.append("file is larger than 10 MB")

        if extension == ".pdf" and file_item.mime_type not in {
            "application/pdf",
            "application/octet-stream",
        }:
            reasons.append("pdf extension does not match mime type")

        file_item.scan_status = "suspicious" if reasons else "clean"
        file_item.scan_details = ", ".join(reasons) if reasons else "no threats found"
        file_item.requires_attention = bool(reasons)

    async def _extract_metadata(self, file_item: StoredFile) -> None:
        if not await self._storage.exists(file_item.stored_name):
            file_item.processing_status = "failed"
            file_item.scan_status = file_item.scan_status or "failed"
            file_item.scan_details = "stored file not found during metadata extraction"
            return

        metadata: dict = {
            "extension": Path(file_item.original_name).suffix.lower(),
            "size_bytes": file_item.size,
            "mime_type": file_item.mime_type,
        }

        if file_item.mime_type.startswith("text/"):
            content = await self._storage.read_text(file_item.stored_name)
            metadata["line_count"] = len(content.splitlines())
            metadata["char_count"] = len(content)
        elif file_item.mime_type == "application/pdf":
            raw = await self._storage.read_bytes(file_item.stored_name)
            metadata["approx_page_count"] = max(raw.count(b"/Type /Page"), 1)

        file_item.metadata_json = metadata
        file_item.processing_status = "processed"

    def _create_alert(self, file_item: StoredFile) -> None:
        if file_item.processing_status == "failed":
            alert = Alert(
                file_id=file_item.id,
                level="critical",
                message="File processing failed",
            )
        elif file_item.requires_attention:
            alert = Alert(
                file_id=file_item.id,
                level="warning",
                message=f"File requires attention: {file_item.scan_details}",
            )
        else:
            alert = Alert(
                file_id=file_item.id,
                level="info",
                message="File processed successfully",
            )

        self._alerts.add(alert)
