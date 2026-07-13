from sqlalchemy import select
from sqlalchemy.ext.asyncio.session import AsyncSession

from src.models import StoredFile


class FileRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_ordered(self) -> list[StoredFile]:
        result = await self.session.execute(
            select(StoredFile).order_by(StoredFile.created_at.desc())
        )
        return list(result.scalars().all())

    async def get(self, file_id: str) -> StoredFile | None:
        return await self.session.get(StoredFile, file_id)

    def add(self, file_item: StoredFile) -> None:
        self.session.add(file_item)

    async def delete(self, file_item: StoredFile) -> None:
        await self.session.delete(file_item)

    async def get_for_processing(self, file_id: str) -> StoredFile | None:
        result = await self.session.execute(
            select(StoredFile).where(StoredFile.id == file_id).with_for_update()
        )
        return result.scalar_one_or_none()
