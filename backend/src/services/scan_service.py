"""Background file processing.

This used to be three Celery tasks (``scan_file_for_threats`` →
``extract_file_metadata`` → ``send_file_alert``), each opening its own session,
re-fetching the same row and committing — i.e. three broker round-trips and
three transactions per file. They were always sequential, so the whole thing
collapses into a single function that does scan + metadata + alert in ONE
transaction. The Celery task in ``src/tasks/tasks.py`` is now a thin wrapper
around :func:`process_file`.
"""

from __future__ import annotations

import logging
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import Settings
from src.db.models import Alert
from src.repositories import alert_repository as alert_repo
from src.repositories import file_repository as file_repo
from src.services.scan_rules import detect_threats, extract_metadata, summarize
from src.storage.local_storage import LocalStorage

log = logging.getLogger(__name__)


async def process_file(
    session: AsyncSession,
    storage: LocalStorage,
    file_id: str,
    settings: Settings,
) -> None:
    """Scan a file, extract metadata and emit the appropriate alert.

    Idempotent-ish: safe to retry; a missing file row is a no-op.
    """
    file_item = await file_repo.get_by_id(session, file_id)
    if not file_item:
        log.warning("scan: file %s not found, skipping", file_id)
        return

    file_item.processing_status = "processing"
    extension = Path(file_item.original_name).suffix.lower()

    reasons = detect_threats(
        extension=extension,
        size=file_item.size,
        mime_type=file_item.mime_type,
        size_threshold=settings.scan_size_threshold_bytes,
    )
    file_item.scan_status, file_item.scan_details, file_item.requires_attention = summarize(reasons)

    stored_path = storage.path_for(file_item.stored_name)
    if not stored_path.exists():
        file_item.processing_status = "failed"
        file_item.scan_status = file_item.scan_status or "failed"
        file_item.scan_details = "stored file not found during metadata extraction"
        await alert_repo.add(
            session,
            Alert(file_id=file_id, level="critical", message="File processing failed"),
        )
        await session.commit()
        log.warning("scan: file %s missing on disk", file_id)
        return

    file_item.metadata_json = extract_metadata(
        stored_path=stored_path,
        mime_type=file_item.mime_type,
        size=file_item.size,
        extension=extension,
        read_limit=settings.metadata_read_limit_bytes,
    )
    file_item.processing_status = "processed"

    if file_item.requires_attention:
        level, message = "warning", f"File requires attention: {file_item.scan_details}"
    else:
        level, message = "info", "File processed successfully"
    await alert_repo.add(session, Alert(file_id=file_id, level=level, message=message))

    await session.commit()
    log.info("scan: file %s processed -> %s", file_id, file_item.scan_status)
