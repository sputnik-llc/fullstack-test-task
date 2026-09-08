from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.db.models import Alert
from app.db.session import async_session_maker
from app.domain.alerts import AlertLevel


async def list_alerts() -> list[Alert]:
    async with async_session_maker() as session:
        result = await session.execute(select(Alert).order_by(Alert.created_at.desc()))
        return list(result.scalars().all())


async def create_alert(file_id: str, level: AlertLevel, message: str) -> Alert | None:
    statement = (
        insert(Alert)
        .values(file_id=file_id, level=level, message=message)
        .on_conflict_do_nothing(constraint="uq_alert_file_level_message")
        .returning(Alert)
    )
    async with async_session_maker() as session:
        result = await session.execute(statement)
        alert = result.scalar_one_or_none()
        await session.commit()
        return alert
