import asyncio

from celery import Celery
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.core.database import async_session_maker
from src.repositories import AlertRepository, FileRepository
from src.services import AlertService, ProcessingService, StorageService

_worker_loop: asyncio.AbstractEventLoop | None = None


def run_in_worker_loop(coroutine):
    global _worker_loop
    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)
    return _worker_loop.run_until_complete(coroutine)


celery_app = Celery("file_tasks", broker=settings.redis_url, backend=settings.redis_url)


def _processing_service(session: AsyncSession) -> ProcessingService:
    return ProcessingService(
        session,
        FileRepository(session),
        StorageService(settings.storage_dir),
        AlertService(session, AlertRepository(session)),
    )


async def _scan_file_for_threats(file_id: str) -> None:
    async with async_session_maker() as session:
        found = await _processing_service(session).scan(file_id)
    if found:
        extract_file_metadata.delay(file_id)


async def _extract_file_metadata(file_id: str) -> None:
    async with async_session_maker() as session:
        found = await _processing_service(session).extract_metadata(file_id)
    if found:
        send_file_alert.delay(file_id)


async def _send_file_alert(file_id: str) -> None:
    async with async_session_maker() as session:
        await _processing_service(session).send_alert(file_id)


@celery_app.task
def scan_file_for_threats(file_id: str) -> None:
    run_in_worker_loop(_scan_file_for_threats(file_id))


@celery_app.task
def extract_file_metadata(file_id: str) -> None:
    run_in_worker_loop(_extract_file_metadata(file_id))


@celery_app.task
def send_file_alert(file_id: str) -> None:
    run_in_worker_loop(_send_file_alert(file_id))
