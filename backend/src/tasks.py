import asyncio

from celery import Celery
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.core.config import settings
from src.services.processing import ProcessingService
from src.storage import file_storage

celery_app = Celery(
    "file_tasks",
    broker=settings.celery_broker_url,
    backend=settings.celery_broker_url,
)

_worker_loop: asyncio.AbstractEventLoop | None = None
_worker_sessionmaker: async_sessionmaker | None = None


def _worker_context() -> tuple[asyncio.AbstractEventLoop, async_sessionmaker]:
    """Return the worker's event loop and sessionmaker, created together.

    The async engine is created inside the same loop that runs the coroutines
    and recreated together with it. This keeps the asyncpg pool bound to the
    live loop and avoids 'Future attached to a different loop' errors.
    """
    global _worker_loop, _worker_sessionmaker
    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)
        engine = create_async_engine(settings.database_url)
        _worker_sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    return _worker_loop, _worker_sessionmaker


async def _process_file(sessionmaker: async_sessionmaker, file_id: str) -> None:
    async with sessionmaker() as session:
        await ProcessingService(session, file_storage).process(file_id)


@celery_app.task
def process_file(file_id: str) -> None:
    """Run the full processing pipeline for a file in a single task."""
    loop, sessionmaker = _worker_context()
    loop.run_until_complete(_process_file(sessionmaker, file_id))
