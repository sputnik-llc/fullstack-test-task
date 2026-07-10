import asyncio
import logging
from pathlib import Path

from celery import Celery, chain

from src.config import STORAGE_DIR, settings
from src.database import async_session_maker
from src.models import Alert, StoredFile

logger = logging.getLogger(__name__)

celery_app = Celery("file_tasks", broker=settings.celery_broker_url, backend=settings.celery_broker_url)

_worker_loop: asyncio.AbstractEventLoop | None = None


def _get_worker_loop() -> asyncio.AbstractEventLoop:
    global _worker_loop
    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)
    return _worker_loop


async def _scan_file_for_threats(file_id: str) -> str:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            logger.warning("File %s not found for scanning", file_id)
            return file_id

        file_item.processing_status = "processing"
        reasons: list[str] = []
        extension = Path(file_item.original_name).suffix.lower()

        if extension in {".exe", ".bat", ".cmd", ".sh", ".js"}:
            reasons.append(f"suspicious extension {extension}")

        if file_item.size > 10 * 1024 * 1024:
            reasons.append("file is larger than 10 MB")

        if extension == ".pdf" and file_item.mime_type not in {"application/pdf", "application/octet-stream"}:
            reasons.append("pdf extension does not match mime type")

        file_item.scan_status = "suspicious" if reasons else "clean"
        file_item.scan_details = ", ".join(reasons) if reasons else "no threats found"
        file_item.requires_attention = bool(reasons)
        await session.commit()

    return file_id


async def _extract_file_metadata(file_id: str) -> str:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return file_id

        stored_path = STORAGE_DIR / file_item.stored_name
        if not stored_path.exists():
            file_item.processing_status = "failed"
            file_item.scan_status = file_item.scan_status or "failed"
            file_item.scan_details = "stored file not found during metadata extraction"
            await session.commit()
            return file_id

        metadata: dict = {
            "extension": Path(file_item.original_name).suffix.lower(),
            "size_bytes": file_item.size,
            "mime_type": file_item.mime_type,
        }

        if file_item.mime_type.startswith("text/"):
            content = stored_path.read_text(encoding="utf-8", errors="ignore")
            metadata["line_count"] = len(content.splitlines())
            metadata["char_count"] = len(content)
        elif file_item.mime_type == "application/pdf":
            raw = stored_path.read_bytes()
            metadata["approx_page_count"] = max(raw.count(b"/Type /Page"), 1)

        file_item.metadata_json = metadata
        file_item.processing_status = "processed"
        await session.commit()

    return file_id


async def _send_file_alert(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        if file_item.processing_status == "failed":
            alert = Alert(file_id=file_id, level="critical", message="File processing failed")
        elif file_item.requires_attention:
            alert = Alert(
                file_id=file_id,
                level="warning",
                message=f"File requires attention: {file_item.scan_details}",
            )
        else:
            return

        session.add(alert)
        await session.commit()


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def scan_file_for_threats(self, file_id: str) -> str:
    return _get_worker_loop().run_until_complete(_scan_file_for_threats(file_id))


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def extract_file_metadata(self, file_id: str) -> str:
    return _get_worker_loop().run_until_complete(_extract_file_metadata(file_id))


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def send_file_alert(self, file_id: str) -> None:
    _get_worker_loop().run_until_complete(_send_file_alert(file_id))


def start_file_pipeline(file_id: str) -> None:
    pipeline = chain(
        scan_file_for_threats.s(file_id),
        extract_file_metadata.s(),
        send_file_alert.s(),
    )
    pipeline.apply_async()
