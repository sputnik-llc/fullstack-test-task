from sqlalchemy import select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import StoredFile
from app.domain.pagination import FileCursor
from app.domain.processing import ProcessingStatus


class FileRepository:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self.session_factory = session_factory

    async def get(self, file_id: str) -> StoredFile | None:
        async with self.session_factory() as session:
            return await session.get(StoredFile, file_id)

    async def list(self, *, limit: int, cursor: FileCursor | None) -> list[StoredFile]:
        statement = (
            select(StoredFile)
            .order_by(StoredFile.created_at.desc(), StoredFile.id.desc())
            .limit(limit)
        )
        if cursor is not None:
            statement = statement.where(
                tuple_(StoredFile.created_at, StoredFile.id) < (cursor.created_at, cursor.id)
            )
        async with self.session_factory() as session:
            result = await session.execute(statement)
            return list(result.scalars().all())

    async def save(self, file_item: StoredFile) -> None:
        async with self.session_factory() as session:
            session.add(file_item)
            await session.commit()

    async def mark_processing_failed(self, file_id: str) -> None:
        async with self.session_factory() as session:
            await session.execute(
                update(StoredFile)
                .where(
                    StoredFile.id == file_id,
                    StoredFile.processing_status.in_(
                        [ProcessingStatus.UPLOADED, ProcessingStatus.PROCESSING]
                    ),
                )
                .values(processing_status=ProcessingStatus.FAILED)
            )
            await session.commit()
