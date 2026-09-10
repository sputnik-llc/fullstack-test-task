from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.core.config import settings
from src.db.models import Alert, StoredFile
from src.domain.alert_rules import build_alert
from src.domain.enums import ProcessingStatus, ScanStatus
from src.domain.metadata import build_metadata, compute_content_stats, detect_content_kind
from src.domain.scan_rules import FileFacts, scan
from src.storage.base import FileStorage

BLOB_MISSING_DETAILS = "stored file not found during metadata extraction"


class PipelineService:
    def __init__(self, session: Session, storage: FileStorage) -> None:
        self._session = session
        self._storage = storage

    def scan(self, file_id: str) -> None:
        file_item = self._session.get(StoredFile, file_id)
        if file_item is None:
            return

        file_item.processing_status = ProcessingStatus.PROCESSING
        self._session.commit()

        result = scan(_facts(file_item))
        file_item.scan_status = result.status
        file_item.scan_details = result.details
        file_item.requires_attention = result.requires_attention
        self._session.commit()

    def extract_metadata(self, file_id: str) -> None:
        file_item = self._session.get(StoredFile, file_id)
        if file_item is None:
            return

        if not self._storage.exists(file_item.stored_name):
            file_item.processing_status = ProcessingStatus.FAILED
            if file_item.scan_status == ScanStatus.PENDING:
                file_item.scan_status = ScanStatus.FAILED
            file_item.scan_details = BLOB_MISSING_DETAILS
            self._session.commit()
            return

        facts = _facts(file_item)
        kind = detect_content_kind(facts.mime_type)
        chunks = _read_in_chunks(self._storage.resolve(file_item.stored_name), settings.upload_chunk_size)

        file_item.metadata_json = build_metadata(facts, compute_content_stats(chunks, kind))
        file_item.processing_status = ProcessingStatus.PROCESSED
        self._session.commit()

    def create_alert(self, file_id: str) -> None:
        file_item = self._session.get(StoredFile, file_id)
        if file_item is None:
            return

        if self._session.scalar(select(Alert.id).where(Alert.file_id == file_id).limit(1)):
            return

        draft = build_alert(
            processing_status=ProcessingStatus(file_item.processing_status),
            requires_attention=file_item.requires_attention,
            scan_details=file_item.scan_details,
        )
        self._session.add(Alert(file_id=file_id, level=draft.level, message=draft.message))
        self._session.commit()


def _facts(file_item: StoredFile) -> FileFacts:
    return FileFacts(
        original_name=file_item.original_name,
        mime_type=file_item.mime_type,
        size=file_item.size,
    )


def _read_in_chunks(path: Path, chunk_size: int) -> Iterator[bytes]:
    with path.open("rb") as stream:
        while chunk := stream.read(chunk_size):
            yield chunk
