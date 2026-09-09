import logging
from pathlib import Path

from app.db.models import StoredFile
from app.domain.alerts import AlertLevel
from app.domain.processing import ProcessingStatus
from app.domain.scan import ScanReason, ScanStatus, format_scan_reasons
from app.repositories.alerts import AlertRepository
from app.repositories.files import FileRepository
from app.services.analyzer import FileAnalyzer
from app.storage.s3 import S3FileStorage

logger = logging.getLogger(__name__)


class FileProcessor:
    def __init__(
        self,
        repository: FileRepository,
        storage: S3FileStorage,
        analyzer: FileAnalyzer,
        alerts: AlertRepository,
    ) -> None:
        self.repository = repository
        self.storage = storage
        self.analyzer = analyzer
        self.alerts = alerts

    async def process(self, file_id: str) -> None:
        file_item = await self.repository.get(file_id)
        if file_item is None:
            return

        file_item.processing_status = ProcessingStatus.PROCESSING
        await self.repository.save(file_item)

        if not await self.storage.exists(file_item.content_hash):
            file_item.processing_status = ProcessingStatus.FAILED
            file_item.scan_status = file_item.scan_status or ScanStatus.FAILED
            file_item.scan_details = [ScanReason.STORED_FILE_NOT_FOUND]
            await self.repository.save(file_item)
            await self._create_alert(file_item)
            return

        threats = self.analyzer.scan(
            original_name=file_item.original_name,
            size=file_item.size,
            mime_type=file_item.mime_type,
        )
        file_item.scan_details = threats
        file_item.scan_status = ScanStatus.SUSPICIOUS if threats else ScanStatus.CLEAN
        file_item.metadata_json = await self.analyzer.extract_metadata(
            file_item.content_hash,
            original_name=file_item.original_name,
            size=file_item.size,
            mime_type=file_item.mime_type,
        )
        file_item.processing_status = ProcessingStatus.PROCESSED
        await self.repository.save(file_item)
        await self._create_alert(file_item)
        logger.debug("File processed successfully", extra={"event_data": {"file_id": file_id}})

    async def _create_alert(self, file_item: StoredFile) -> None:
        if file_item.processing_status == ProcessingStatus.FAILED:
            level = AlertLevel.CRITICAL
            message = "File processing failed"
        elif file_item.scan_details:
            level = AlertLevel.WARNING
            details = format_scan_reasons(
                file_item.scan_details, Path(file_item.original_name).suffix.lower()
            )
            message = f"File requires attention: {details}"
        else:
            level = AlertLevel.INFO
            message = "File processed successfully"
        await self.alerts.create(file_id=file_item.id, level=level, message=message)
