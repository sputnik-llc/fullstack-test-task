from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Alert
from src.repositories.alert import AlertRepository


class AlertService:
    """Business logic for alerts."""

    def __init__(self, session: AsyncSession) -> None:
        self._alerts = AlertRepository(session)

    async def list(self) -> list[Alert]:
        return await self._alerts.list_ordered()
