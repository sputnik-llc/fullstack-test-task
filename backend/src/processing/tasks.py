import asyncio

from celery import Celery

from src.alerts.repository import AlertRepository
from src.core.config import CELERY_BROKER_URL, STORAGE_DIR
from src.core.database import async_session_maker
from src.files.repository import FileRepository
from src.files.storage import FileStorage
from src.processing.service import ProcessingService

celery_app = Celery(
    "file_tasks",
    broker=CELERY_BROKER_URL,
    backend=CELERY_BROKER_URL,
)


def enqueue_file_processing(file_id: str) -> None:
    process_file.delay(file_id)


async def _process_file(file_id: str) -> None:
    async with async_session_maker() as session:
        service = ProcessingService(
            session=session,
            file_repository=FileRepository(session),
            alert_repository=AlertRepository(session),
            storage=FileStorage(STORAGE_DIR),
        )
        await service.process(file_id)


@celery_app.task
def process_file(file_id: str) -> None:
    asyncio.run(_process_file(file_id))