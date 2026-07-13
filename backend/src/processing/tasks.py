import asyncio

from celery import Celery
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.alerts.repository import AlertRepository
from src.core.config import CELERY_BROKER_URL, STORAGE_DIR, get_db_url
from src.files.repository import FileRepository
from src.files.storage import FileStorage
from src.processing.service import ProcessingService

celery_app = Celery(
    "file_tasks",
    broker=CELERY_BROKER_URL,
    backend=CELERY_BROKER_URL,
)

_worker_loop: asyncio.AbstractEventLoop | None = None
_worker_session_maker: async_sessionmaker[AsyncSession] | None = None


def enqueue_file_processing(file_id: str) -> None:
    process_file.delay(file_id)


def _get_worker_context() -> tuple[
    asyncio.AbstractEventLoop,
    async_sessionmaker[AsyncSession],
]:
    global _worker_loop, _worker_session_maker

    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)

        engine = create_async_engine(get_db_url())
        _worker_session_maker = async_sessionmaker(
            engine,
            expire_on_commit=False,
        )

    if _worker_session_maker is None:
        raise RuntimeError("Worker session maker was not initialized")

    return _worker_loop, _worker_session_maker


async def _process_file(
    session_maker: async_sessionmaker[AsyncSession],
    file_id: str,
) -> None:
    async with session_maker() as session:
        service = ProcessingService(
            session=session,
            file_repository=FileRepository(session),
            alert_repository=AlertRepository(session),
            storage=FileStorage(STORAGE_DIR),
        )
        await service.process(file_id)


@celery_app.task
def process_file(file_id: str) -> None:
    loop, session_maker = _get_worker_context()
    loop.run_until_complete(_process_file(session_maker, file_id))