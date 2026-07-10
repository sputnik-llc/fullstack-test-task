from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app_settings import settings

worker_engine: AsyncEngine = create_async_engine(
    settings.db.url,
    echo=settings.debug,
    poolclass=NullPool,
)

worker_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=worker_engine,
    expire_on_commit=False,
    autoflush=False,
)
