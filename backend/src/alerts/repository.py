from sqlalchemy import select
from sqlalchemy.ext.asyncio.session import AsyncSession

from src.models import Alert


class AlertRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_ordered(self) -> list[Alert]:
        result = await self.session.execute(
            select(Alert).order_by(Alert.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_for_file(self, file_id: str) -> Alert | None:
        result = await self.session.execute(
            select(Alert).where(Alert.file_id == file_id).limit(1)
        )
        return result.scalar_one_or_none()

    def add(self, alert: Alert) -> None:
        self.session.add(alert)
