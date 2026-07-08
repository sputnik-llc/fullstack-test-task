"""Background tasks.

The original code had three tasks chained via ``.delay()`` and ran async
SQLAlchemy inside the sync worker through a hand-rolled, module-global event
loop. Here there is a single task per file, executed under a fresh event loop
(``asyncio.run``). Because asyncpg connections are bound to the loop they were
created on, the worker engine uses ``NullPool`` so no connection is ever reused
across loops.
"""

from __future__ import annotations

import asyncio

from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.core.config import get_settings
from src.services.scan_service import process_file
from src.storage.local_storage import LocalStorage
from src.tasks.celery_app import celery_app

settings = get_settings()

_worker_engine = create_async_engine(settings.db_url, poolclass=pool.NullPool)
WorkerSession = async_sessionmaker(_worker_engine, expire_on_commit=False)
_storage = LocalStorage(settings.storage_dir)


async def _process_uploaded_file(file_id: str) -> None:
    async with WorkerSession() as session:
        await process_file(session, _storage, file_id, settings)


@celery_app.task(name="src.tasks.tasks.process_uploaded_file")  # type: ignore[untyped-decorator]
def process_uploaded_file(file_id: str) -> None:
    """Scan + extract metadata + emit alert for one uploaded file."""
    asyncio.run(_process_uploaded_file(file_id))
