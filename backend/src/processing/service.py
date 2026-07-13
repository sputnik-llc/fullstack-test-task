from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from src.alerts.repository import AlertRepository
from src.files.repository import FileRepository
from src.files.storage import FileStorage
from src.models import Alert, StoredFile
from src.processing.scan_rules import scan_file


class ProcessingService:
    def __init__(
        self,
        session: AsyncSession,
        file_repository: FileRepository,
        alert_repository: AlertRepository,
        storage: FileStorage,
    ):
        self.session = session
        self.file_repository = file_repository
        self.alert_repository = alert_repository
        self.storage = storage

    async def process(self, file_id: str) -> None:
        file_item = await self.file_repository.get_for_processing(file_id)
        if file_item is None or file_item.processing_status in {"processed", "failed"}:
            return

        file_item.processing_status = "processing"

        try:
            stored_path = self.storage.get_path(file_item.stored_name)
        except FileNotFoundError:
            file_item.processing_status = "failed"
            file_item.scan_status = file_item.scan_status or "failed"
            file_item.scan_details = "stored file not found during metadata extraction"
            await self._create_alert_if_absent(file_item)
            await self.session.commit()
            return

        result = scan_file(
            original_name=file_item.original_name,
            mime_type=file_item.mime_type,
            size=file_item.size,
        )
        file_item.scan_status = result.status
        file_item.scan_details = result.details
        file_item.requires_attention = result.requires_attention
        file_item.metadata_json = self._extract_metadata(file_item, stored_path)
        file_item.processing_status = "processed"

        await self._create_alert_if_absent(file_item)
        await self.session.commit()

    def _extract_metadata(self, file_item: StoredFile, stored_path: Path) -> dict:
        metadata = {
            "extension": Path(file_item.original_name).suffix.lower(),
            "size_bytes": file_item.size,
            "mime_type": file_item.mime_type,
        }

        if file_item.mime_type.startswith("text/"):
            content = stored_path.read_text(encoding="utf-8", errors="ignore")
            metadata["line_count"] = len(content.splitlines())
            metadata["char_count"] = len(content)
        elif file_item.mime_type == "application/pdf":
            content = stored_path.read_bytes()
            metadata["approx_page_count"] = max(content.count(b"/Type /Page"), 1)

        return metadata

    async def _create_alert_if_absent(self, file_item: StoredFile) -> None:
        if await self.alert_repository.get_for_file(file_item.id):
            return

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

        self.alert_repository.add(alert)
