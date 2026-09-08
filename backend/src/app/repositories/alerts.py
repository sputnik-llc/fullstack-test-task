from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import Alert
from app.domain.alerts import AlertLevel


class AlertRepository:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self.session_factory = session_factory

    async def list(self) -> list[Alert]:
        async with self.session_factory() as session:
            result = await session.execute(select(Alert).order_by(Alert.created_at.desc()))
            return list(result.scalars().all())

    async def create(self, file_id: str, level: AlertLevel, message: str) -> Alert | None:
        statement = (
            insert(Alert)
            .values(file_id=file_id, level=level, message=message)
            .on_conflict_do_nothing(constraint="uq_alert_file_level_message")
            .returning(Alert)
        )
        async with self.session_factory() as session:
            result = await session.execute(statement)
            alert = result.scalar_one_or_none()
            await session.commit()
            return alert
