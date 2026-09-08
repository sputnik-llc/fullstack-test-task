from app.domain.processing import ProcessingStatus
from app.domain.scan import ScanReason, ScanStatus
from app.repositories.files import FileRepository
from app.services.analyzer import FileAnalyzer
from app.storage.local import LocalFileStorage


class FileProcessor:
    def __init__(self, repository: FileRepository, storage: LocalFileStorage, analyzer: FileAnalyzer) -> None:
        self.repository = repository
        self.storage = storage
        self.analyzer = analyzer

    async def process(self, file_id: str) -> bool:
        """Return whether the file has a saved result to report in an alert."""
        file_item = await self.repository.get(file_id)
        if file_item is None:
            return False

        file_item.processing_status = ProcessingStatus.PROCESSING
        await self.repository.save(file_item)

        if not self.storage.exists(file_item.content_hash):
            file_item.processing_status = ProcessingStatus.FAILED
            file_item.scan_status = file_item.scan_status or ScanStatus.FAILED
            file_item.scan_details = [ScanReason.STORED_FILE_NOT_FOUND]
            await self.repository.save(file_item)
            return True

        threats = self.analyzer.scan(
            original_name=file_item.original_name,
            size=file_item.size,
            mime_type=file_item.mime_type,
        )
        file_item.scan_details = threats
        file_item.scan_status = ScanStatus.SUSPICIOUS if threats else ScanStatus.CLEAN
        file_item.metadata_json = self.analyzer.extract_metadata(
            file_item.content_hash,
            original_name=file_item.original_name,
            size=file_item.size,
            mime_type=file_item.mime_type,
        )
        file_item.processing_status = ProcessingStatus.PROCESSED
        await self.repository.save(file_item)
        return True
