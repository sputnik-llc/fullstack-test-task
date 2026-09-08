import asyncio
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.db.models import StoredFile
from app.domain.alerts import AlertLevel
from app.domain.processing import ProcessingStatus
from app.domain.scan import MAX_FILE_SIZE_BYTES, SUSPICIOUS_EXTENSIONS, ScanReason, ScanStatus, format_scan_reasons
from app.config import STORAGE_DIR, DB_URL
from app.services.alerts import create_alert
from app.worker.app import celery_app
from app.worker.retry import TASK_RETRY_OPTIONS

_worker_loop: asyncio.AbstractEventLoop | None = None


def run_in_worker_loop(coroutine):
    global _worker_loop
    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)
    return _worker_loop.run_until_complete(coroutine)


engine = create_async_engine(DB_URL)
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


def _scan_file_for_threats(*, original_name: str, size: int, mime_type: str) -> list[str]:
    threats: list[str] = []
    extension = Path(original_name).suffix.lower()

    if extension in SUSPICIOUS_EXTENSIONS:
        threats.append(ScanReason.SUSPICIOUS_EXTENSION)

    if size > MAX_FILE_SIZE_BYTES:
        threats.append(ScanReason.FILE_TOO_LARGE)

    if extension == ".pdf" and mime_type not in {"application/pdf", "application/octet-stream"}:
        threats.append(ScanReason.PDF_MIME_TYPE_MISMATCH)

    return threats


def _extract_file_metadata(
    stored_path: Path, *, original_name: str, size: int, mime_type: str,
) -> dict[str, str | int]:
    metadata: dict[str, str | int] = {
        "extension": Path(original_name).suffix.lower(),
        "size_bytes": size,
        "mime_type": mime_type,
    }

    if mime_type.startswith("text/"):
        content = stored_path.read_text(encoding="utf-8", errors="ignore")
        metadata["line_count"] = len(content.splitlines())
        metadata["char_count"] = len(content)
    elif mime_type == "application/pdf":
        content = stored_path.read_bytes()
        metadata["approx_page_count"] = max(content.count(b"/Type /Page"), 1)

    return metadata


async def _process_file(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        file_item.processing_status = ProcessingStatus.PROCESSING
        await session.commit()

        stored_path = STORAGE_DIR / file_item.content_hash
        if not stored_path.exists():
            file_item.processing_status = ProcessingStatus.FAILED
            file_item.scan_status = file_item.scan_status or ScanStatus.FAILED
            file_item.scan_details = [ScanReason.STORED_FILE_NOT_FOUND]
            await session.commit()
            send_file_alert.delay(file_id)
            return

        threats = _scan_file_for_threats(
            original_name=file_item.original_name,
            size=file_item.size,
            mime_type=file_item.mime_type,
        )
        file_item.scan_details = threats
        file_item.scan_status = ScanStatus.SUSPICIOUS if threats else ScanStatus.CLEAN

        file_item.metadata_json = _extract_file_metadata(
            stored_path,
            original_name=file_item.original_name,
            size=file_item.size,
            mime_type=file_item.mime_type,
        )
        file_item.processing_status = ProcessingStatus.PROCESSED
        await session.commit()

    send_file_alert.delay(file_id)


async def _send_file_alert(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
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

    await create_alert(file_id=file_id, level=level, message=message)


@celery_app.task(**TASK_RETRY_OPTIONS)
def process_file(file_id: str) -> None:
    run_in_worker_loop(_process_file(file_id))


@celery_app.task(**TASK_RETRY_OPTIONS)
def send_file_alert(file_id: str) -> None:
    run_in_worker_loop(_send_file_alert(file_id))
