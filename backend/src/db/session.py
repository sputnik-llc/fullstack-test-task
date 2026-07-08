"""Async engine + session factory used by the API layer.

The Celery worker builds its own engine (with ``NullPool``) in
``src/tasks/tasks.py`` so it can safely drive async code with a fresh event
loop per task.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import get_settings

settings = get_settings()
engine = create_async_engine(
    settings.db_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    future=True,
)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_session() -> AsyncGenerator[AsyncSession]:
    """FastAPI dependency: yield a session bound to the request lifecycle."""
    async with AsyncSessionLocal() as session:
        yield session
