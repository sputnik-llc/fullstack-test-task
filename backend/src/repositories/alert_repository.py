from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import Alert


async def list_alerts(session: AsyncSession, *, limit: int = 100, offset: int = 0) -> list[Alert]:
    stmt = select(Alert).order_by(Alert.created_at.desc()).limit(limit).offset(offset)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def add(session: AsyncSession, alert: Alert) -> Alert:
    session.add(alert)
    await session.flush()
    return alert
