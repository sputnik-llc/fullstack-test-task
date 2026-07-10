from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Alert


class AlertRepository:
    """Data access for the alerts table."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_ordered(self) -> list[Alert]:
        result = await self._session.execute(
            select(Alert).order_by(Alert.created_at.desc())
        )
        return list(result.scalars().all())

    def add(self, alert: Alert) -> None:
        self._session.add(alert)
