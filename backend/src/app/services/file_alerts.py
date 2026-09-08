from pathlib import Path

from app.domain.alerts import AlertLevel
from app.domain.processing import ProcessingStatus
from app.domain.scan import format_scan_reasons
from app.repositories.alerts import AlertRepository
from app.repositories.files import FileRepository


class FileAlertProcessor:
    def __init__(self, files: FileRepository, alerts: AlertRepository) -> None:
        self.files = files
        self.alerts = alerts

    async def process(self, file_id: str) -> None:
        file_item = await self.files.get(file_id)
        if file_item is None:
            return
        if file_item.processing_status == ProcessingStatus.FAILED:
            level = AlertLevel.CRITICAL
            message = "File processing failed"
        elif file_item.scan_details:
            level = AlertLevel.WARNING
            details = format_scan_reasons(file_item.scan_details, Path(file_item.original_name).suffix.lower())
            message = f"File requires attention: {details}"
        else:
            level = AlertLevel.INFO
            message = "File processed successfully"
        await self.alerts.create(file_id=file_id, level=level, message=message)
