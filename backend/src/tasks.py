import asyncio
import os
from celery import Celery
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from src.domain.alert_rules import build_alert
from src.domain.enums import ProcessingStatus, ScanStatus
from src.domain.metadata import ContentKind, ContentStats, build_metadata, detect_content_kind
from src.domain.scan_rules import FileFacts, scan
from src.models import Alert, StoredFile
from src.service import STORAGE_DIR, DB_URL

REDIS_URL = os.environ.get("REDIS_URL", "redis://backend-redis:6379/0")
_worker_loop: asyncio.AbstractEventLoop | None = None


def run_in_worker_loop(coroutine):
    global _worker_loop
    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)
    return _worker_loop.run_until_complete(coroutine)


celery_app = Celery("file_tasks", broker=REDIS_URL, backend=REDIS_URL)
engine = create_async_engine(DB_URL)
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


def _file_facts(file_item: StoredFile) -> FileFacts:
    return FileFacts(
        original_name=file_item.original_name,
        mime_type=file_item.mime_type,
        size=file_item.size,
    )


async def _scan_file_for_threats(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        result = scan(_file_facts(file_item))

        file_item.processing_status = ProcessingStatus.PROCESSING
        file_item.scan_status = result.status
        file_item.scan_details = result.details
        file_item.requires_attention = result.requires_attention
        await session.commit()

    extract_file_metadata.delay(file_id)


async def _extract_file_metadata(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        stored_path = STORAGE_DIR / file_item.stored_name
        if not stored_path.exists():
            file_item.processing_status = ProcessingStatus.FAILED
            file_item.scan_status = file_item.scan_status or ScanStatus.FAILED
            file_item.scan_details = "stored file not found during metadata extraction"
            await session.commit()
            send_file_alert.delay(file_id)
            return

        facts = _file_facts(file_item)
        kind = detect_content_kind(facts.mime_type)
        stats = ContentStats()

        if kind is ContentKind.TEXT:
            content = stored_path.read_text(encoding="utf-8", errors="ignore")
            stats = ContentStats(line_count=len(content.splitlines()), char_count=len(content))
        elif kind is ContentKind.PDF:
            stats = ContentStats(pdf_page_count=stored_path.read_bytes().count(b"/Type /Page"))

        file_item.metadata_json = build_metadata(facts, stats)
        file_item.processing_status = ProcessingStatus.PROCESSED
        await session.commit()

    send_file_alert.delay(file_id)


async def _send_file_alert(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        draft = build_alert(
            processing_status=ProcessingStatus(file_item.processing_status),
            requires_attention=file_item.requires_attention,
            scan_details=file_item.scan_details,
        )

        session.add(Alert(file_id=file_id, level=draft.level, message=draft.message))
        await session.commit()


@celery_app.task
def scan_file_for_threats(file_id: str) -> None:
    run_in_worker_loop(_scan_file_for_threats(file_id))


@celery_app.task
def extract_file_metadata(file_id: str) -> None:
    run_in_worker_loop(_extract_file_metadata(file_id))


@celery_app.task
def send_file_alert(file_id: str) -> None:
    run_in_worker_loop(_send_file_alert(file_id))
