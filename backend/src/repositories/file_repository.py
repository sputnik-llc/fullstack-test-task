"""Data-access layer for files.

Repositories own SQL only. They take the session as a parameter (dependency
injection) so they are trivially testable and reusable from both the API and
the Celery worker. They never commit — transaction boundaries live in the
service layer.
"""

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
    await session.flush()  # populate server-side defaults (id is client-set, but keep symmetry)
    return file


async def delete(session: AsyncSession, file: StoredFile) -> None:
    await session.delete(file)
