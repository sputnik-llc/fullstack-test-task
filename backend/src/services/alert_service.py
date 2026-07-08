from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import Alert
from src.repositories import alert_repository as alert_repo


async def list_alerts(session: AsyncSession) -> list[Alert]:
    return await alert_repo.list_alerts(session)
