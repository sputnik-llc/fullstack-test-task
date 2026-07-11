from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from src.db.session import get_session_factory


async def db_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: async SQLAlchemy session на запрос."""
    factory = get_session_factory()
    async with factory() as session:
        yield session
