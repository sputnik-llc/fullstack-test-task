from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import StoredFile


class FileRepository:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self.session_factory = session_factory

    async def get(self, file_id: str) -> StoredFile | None:
        async with self.session_factory() as session:
            return await session.get(StoredFile, file_id)

    async def list(self) -> list[StoredFile]:
        async with self.session_factory() as session:
            result = await session.execute(
                select(StoredFile).order_by(StoredFile.created_at.desc())
            )
            return list(result.scalars().all())

    async def save(self, file_item: StoredFile) -> None:
        async with self.session_factory() as session:
            session.add(file_item)
            await session.commit()
