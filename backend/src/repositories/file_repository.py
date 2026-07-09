from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import StoredFile


async def list_files(
    session: AsyncSession, *, limit: int = 100, offset: int = 0
) -> list[StoredFile]:
    stmt = select(StoredFile).order_by(StoredFile.created_at.desc()).limit(limit).offset(offset)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_by_id(session: AsyncSession, file_id: str) -> StoredFile | None:
    return await session.get(StoredFile, file_id)


async def add(session: AsyncSession, file: StoredFile) -> StoredFile:
    session.add(file)
    await session.flush()
    return file


async def delete(session: AsyncSession, file: StoredFile) -> None:
    await session.delete(file)
