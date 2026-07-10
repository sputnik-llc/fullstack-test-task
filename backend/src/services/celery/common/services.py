from pathlib import Path
from typing import TYPE_CHECKING, final

from app_settings import settings
from core.alerts.repository import AlertsRepository
from core.files.repository import FilesRepository

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from core.files.models import StoredFile

SUSPICIOUS_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".js"}
MAX_SAFE_SIZE = 10 * 1024 * 1024
PDF_ALLOWED_MIME = {"application/pdf", "application/octet-stream"}


@final
class FileService:
    """Runs the whole file-processing pipeline."""

    def __init__(self, session: AsyncSession) -> None:
        self.files_repository = FilesRepository(session=session)
        self.alerts_repository = AlertsRepository(session=session)

    async def process(self, file_id: str) -> None:
        """Scan the file, extract its metadata and raise a matching alert."""
        file_item = await self.files_repository.get(pk=file_id)
        if file_item is None:
            return

        file_item.processing_status = "processing"
        self._scan(file_item=file_item)
        await self.files_repository.save(entity=file_item)

        self._extract_metadata(file_item=file_item)
        await self.files_repository.save(entity=file_item)
        data = self._alert_payload(file_item=file_item)
        await self.alerts_repository.create(data=data)

    @staticmethod
    def _scan(file_item: StoredFile) -> None:
        """Flag the file by suspicious extension, size or PDF mime mismatch."""
        reasons: list[str] = []
        extension = Path(file_item.original_name).suffix.lower()
        if extension in SUSPICIOUS_EXTENSIONS:
            reasons.append(f"suspicious extension {extension}")
        if file_item.size > MAX_SAFE_SIZE:
            reasons.append("file is larger than 10 MB")
        if extension == ".pdf" and file_item.mime_type not in PDF_ALLOWED_MIME:
            reasons.append("pdf extension does not match mime type")

        file_item.scan_status = "suspicious" if reasons else "clean"
        file_item.scan_details = (
            ", ".join(reasons) if reasons else "no threats found"
        )
        file_item.requires_attention = bool(reasons)

    @staticmethod
    def _extract_metadata(file_item: StoredFile) -> None:
        """Collect file metadata and mark the file processed or failed."""
        stored_path = settings.storage.files_dir / file_item.stored_name
        if not stored_path.exists():
            file_item.processing_status = "failed"
            file_item.scan_status = file_item.scan_status or "failed"
            file_item.scan_details = (
                "stored file not found during metadata extraction"
            )
            return

        metadata: dict[str, object] = {
            "extension": Path(file_item.original_name).suffix.lower(),
            "size_bytes": file_item.size,
            "mime_type": file_item.mime_type,
        }
        if file_item.mime_type.startswith("text/"):
            text_content = stored_path.read_text(
                encoding="utf-8", errors="ignore"
            )
            metadata["line_count"] = len(text_content.splitlines())
            metadata["char_count"] = len(text_content)
        elif file_item.mime_type == "application/pdf":
            pdf_content = stored_path.read_bytes()
            metadata["approx_page_count"] = max(
                pdf_content.count(b"/Type /Page"), 1
            )

        file_item.metadata_json = metadata
        file_item.processing_status = "processed"

    @staticmethod
    def _alert_payload(file_item: StoredFile) -> dict[str, str]:
        """Build the alert level and message for the processed file."""
        if file_item.processing_status == "failed":
            level, message = "critical", "File processing failed"
        elif file_item.requires_attention:
            level, message = (
                "warning",
                f"File requires attention: {file_item.scan_details}",
            )
        else:
            level, message = "info", "File processed successfully"
        return {"file_id": file_item.id, "level": level, "message": message}
