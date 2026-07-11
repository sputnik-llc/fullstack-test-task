from __future__ import annotations

import logging
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from src.data import alerts as alerts_data
from src.data import files as files_data
from src.scan.rules import evaluate_scan
from src.settings import Settings, get_settings
from src.storage.local import resolve_under_storage

logger = logging.getLogger(__name__)


def _extract_metadata(
    *,
    path: Path,
    original_name: str,
    mime_type: str,
    size: int,
    settings: Settings,
) -> dict:
    """
    Извлечь метаданные файла с ограничением объёма чтения.

    Args:
        path: путь к объекту в storage.
        original_name: исходное имя файла.
        mime_type: MIME-тип.
        size: размер в байтах.
        settings: лимиты чтения text/pdf.
    """
    metadata: dict = {
        "extension": Path(original_name).suffix.lower(),
        "size_bytes": size,
        "mime_type": mime_type,
    }
    if mime_type.startswith("text/"):
        raw = path.read_bytes()[: settings.metadata_text_read_limit]
        content = raw.decode("utf-8", errors="ignore")
        metadata["line_count"] = len(content.splitlines())
        metadata["char_count"] = len(content)
    elif mime_type == "application/pdf":
        raw = path.read_bytes()[: settings.metadata_pdf_read_limit]
        metadata["approx_page_count"] = max(raw.count(b"/Type /Page"), 1)
    return metadata


async def run_file_pipeline(*, session: AsyncSession, file_id: str) -> None:
    """
    Единый pipeline: scan → metadata → alert.

    Args:
        session: async SQLAlchemy-сессия worker-а.
        file_id: UUID файла.

    Notes:
        Идемпотентен для уже processed+alerted записей.
        При отсутствии файла на диске выставляет failed + critical alert.
    """
    settings = get_settings()
    row = await files_data.get_pipeline_row(session=session, file_id=file_id)
    if row is None:
        logger.warning("pipeline skip missing file_id=%s", file_id)
        return

    if row.processing_status == "processed" and await alerts_data.alert_exists_for_file(
        session=session, file_id=file_id
    ):
        logger.info("pipeline noop already processed file_id=%s", file_id)
        return

    logger.info("pipeline started file_id=%s", file_id)
    await files_data.update_pipeline_fields(
        session=session,
        file_id=file_id,
        processing_status="processing",
    )
    await session.commit()

    scan = evaluate_scan(
        original_name=row.original_name,
        mime_type=row.mime_type,
        size=row.size,
        size_threshold_bytes=settings.scan_size_threshold_bytes,
    )
    await files_data.update_pipeline_fields(
        session=session,
        file_id=file_id,
        scan_status=scan.scan_status,
        scan_details=scan.scan_details,
        requires_attention=scan.requires_attention,
    )
    await session.commit()

    path = resolve_under_storage(stored_name=row.stored_name, settings=settings)
    if not path.exists():
        await files_data.update_pipeline_fields(
            session=session,
            file_id=file_id,
            processing_status="failed",
            scan_status=scan.scan_status or "failed",
            scan_details="stored file not found during metadata extraction",
        )
        if not await alerts_data.alert_exists_for_file(session=session, file_id=file_id):
            await alerts_data.insert_alert(
                session=session,
                file_id=file_id,
                level="critical",
                message="File processing failed",
            )
        await session.commit()
        logger.error("pipeline failed missing disk file file_id=%s", file_id)
        return

    try:
        metadata = _extract_metadata(
            path=path,
            original_name=row.original_name,
            mime_type=row.mime_type,
            size=row.size,
            settings=settings,
        )
        await files_data.update_pipeline_fields(
            session=session,
            file_id=file_id,
            metadata_json=metadata,
            processing_status="processed",
        )
        await session.commit()
    except Exception as exc:
        await session.rollback()
        await files_data.update_pipeline_fields(
            session=session,
            file_id=file_id,
            processing_status="failed",
            scan_status=scan.scan_status or "failed",
            scan_details=f"metadata extraction failed: {type(exc).__name__}",
        )
        if not await alerts_data.alert_exists_for_file(session=session, file_id=file_id):
            await alerts_data.insert_alert(
                session=session,
                file_id=file_id,
                level="critical",
                message="File processing failed",
            )
        await session.commit()
        logger.error(
            "pipeline metadata failed file_id=%s reason=%s",
            file_id,
            exc,
            exc_info=True,
        )
        return

    row = await files_data.get_pipeline_row(session=session, file_id=file_id)
    assert row is not None

    if not await alerts_data.alert_exists_for_file(session=session, file_id=file_id):
        if row.processing_status == "failed":
            level, message = "critical", "File processing failed"
        elif row.requires_attention:
            level = "warning"
            message = f"File requires attention: {row.scan_details}"
        else:
            level, message = "info", "File processed successfully"
        await alerts_data.insert_alert(
            session=session,
            file_id=file_id,
            level=level,
            message=message,
        )
        await session.commit()

    logger.info(
        "pipeline finished file_id=%s status=%s scan=%s",
        file_id,
        row.processing_status,
        row.scan_status,
    )
