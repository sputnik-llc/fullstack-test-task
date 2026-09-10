import asyncio
from collections.abc import Iterator
from pathlib import Path

from celery import Celery

from src.core.config import settings
from src.db.alert import Alert
from src.db.file import StoredFile
from src.db.session import async_session_factory
from src.domain.alert_rules import build_alert
from src.domain.enums import ProcessingStatus, ScanStatus
from src.domain.metadata import build_metadata, compute_content_stats, detect_content_kind
from src.domain.scan_rules import FileFacts, scan
from src.storage.provider import get_storage

_worker_loop: asyncio.AbstractEventLoop | None = None


def run_in_worker_loop(coroutine):
    global _worker_loop
    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)
    return _worker_loop.run_until_complete(coroutine)


celery_app = Celery("file_tasks", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.broker_connection_timeout = settings.broker_timeout_seconds
celery_app.conf.broker_transport_options = {
    "socket_connect_timeout": settings.broker_timeout_seconds,
    "socket_timeout": settings.broker_timeout_seconds,
}


def _file_facts(file_item: StoredFile) -> FileFacts:
    return FileFacts(
        original_name=file_item.original_name,
        mime_type=file_item.mime_type,
        size=file_item.size,
    )


def _read_in_chunks(path: Path, chunk_size: int) -> Iterator[bytes]:
    """Отдаёт файл кусками: пиковая память O(чанк), а не O(файл)."""
    with path.open("rb") as stream:
        while chunk := stream.read(chunk_size):
            yield chunk


async def _scan_file_for_threats(file_id: str) -> None:
    async with async_session_factory() as session:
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
    async with async_session_factory() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        storage = get_storage()
        if not storage.exists(file_item.stored_name):
            file_item.processing_status = ProcessingStatus.FAILED
            if file_item.scan_status == ScanStatus.PENDING:
                file_item.scan_status = ScanStatus.FAILED
            file_item.scan_details = "stored file not found during metadata extraction"
            await session.commit()
            send_file_alert.delay(file_id)
            return

        facts = _file_facts(file_item)
        kind = detect_content_kind(facts.mime_type)
        # Генератор ленивый: для типов без метрик файл не откроется вовсе.
        chunks = _read_in_chunks(storage.resolve(file_item.stored_name), settings.upload_chunk_size)
        stats = compute_content_stats(chunks, kind)

        file_item.metadata_json = build_metadata(facts, stats)
        file_item.processing_status = ProcessingStatus.PROCESSED
        await session.commit()

    send_file_alert.delay(file_id)


async def _send_file_alert(file_id: str) -> None:
    async with async_session_factory() as session:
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
