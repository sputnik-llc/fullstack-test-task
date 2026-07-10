import asyncio

from celery import Celery

from src.core.config import CELERY_BROKER_URL
from src.core.db import async_session_maker
from src.repositories.files_repo import FileRepository
from src.services import alert_service, metadata_service, scan_service

_worker_loop: asyncio.AbstractEventLoop | None = None


def run_in_worker_loop(coroutine):
    global _worker_loop
    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)
    return _worker_loop.run_until_complete(coroutine)


celery_app = Celery("file_tasks", broker=CELERY_BROKER_URL, backend=CELERY_BROKER_URL)


async def _process_file(file_id: str) -> None:
    async with async_session_maker() as session:
        repo = FileRepository(session)
        file_item = await repo.get_by_id(file_id)
        if not file_item:
            return

        file_item.processing_status = "processing"
        await repo.save(file_item)

        scan_result = scan_service.run_threat_scan(file_item)
        file_item.scan_status = scan_result.scan_status
        file_item.scan_details = scan_result.scan_details
        file_item.requires_attention = scan_result.requires_attention

        metadata_result = metadata_service.extract_metadata(file_item)
        file_item.metadata_json = metadata_result.metadata_json
        file_item.processing_status = metadata_result.processing_status
        if metadata_result.scan_status is not None:
            file_item.scan_status = metadata_result.scan_status
        if metadata_result.scan_details is not None:
            file_item.scan_details = metadata_result.scan_details
        await repo.save(file_item)

        alert = alert_service.build_alert(file_item)
        session.add(alert)
        await session.commit()


@celery_app.task
def process_file_task(file_id: str) -> None:
    run_in_worker_loop(_process_file(file_id))
