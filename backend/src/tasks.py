import asyncio
from typing import Awaitable
from threading import local
from typing import AsyncGenerator
from contextlib import asynccontextmanager
from celery import Celery
from sqlalchemy.ext.asyncio import async_sessionmaker
from src.storage import create_session, get_async_sessionmaker
from src.services import TasksService
from src.config import Settings, init_settings
from src.repositories import FileDirRepository, StroedFileSqlRepository, AlertsSqlRepository

_settings: Settings = init_settings()
_sessionmaker: async_sessionmaker = get_async_sessionmaker(
    db_config=_settings.database,
    application_name=_settings.SERVICE_NAME,
)
thread_data = local()

celery_app = Celery(_settings.SERVICE_NAME, broker=_settings.CELERY_BROKER_URL, backend=_settings.CELERY_BROKER_URL)


def run_in_worker_loop(coroutine: Awaitable):
    loop: asyncio.AbstractEventLoop | None = getattr(thread_data, "loop", None)

    if loop is None or loop.is_closed():
        thread_data.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(thread_data.loop)

    return thread_data.loop.run_until_complete(coroutine)


async def _scan_file_for_threats(file_id: str) -> None:
    async with task_service() as service:
        res = await service.scan_file_for_threats(file_id)

    if res:
        extract_file_metadata.delay(file_id)


async def _extract_file_metadata(file_id: str) -> None:
    async with task_service() as service:
        res = await service.extract_file_metadata(file_id)

    if res:
        send_file_alert.delay(file_id)


async def _send_file_alert(file_id: str) -> None:
    async with task_service() as service:
        await service.send_file_alert(file_id)


@asynccontextmanager
async def task_service() -> AsyncGenerator[TasksService]:
    async with create_session(_sessionmaker) as session:
        service = TasksService(
            file_db_repository=StroedFileSqlRepository(session),
            alert_db_repository=AlertsSqlRepository(session),
            file_dir_repository=FileDirRepository(dir=_settings.storage_dir),
        )
        yield service


@celery_app.task()
def scan_file_for_threats(file_id: str) -> None:
    run_in_worker_loop(_scan_file_for_threats(file_id))


@celery_app.task()
def extract_file_metadata(file_id: str) -> None:
    run_in_worker_loop(_extract_file_metadata(file_id))


@celery_app.task()
def send_file_alert(file_id: str) -> None:
    run_in_worker_loop(_send_file_alert(file_id))
