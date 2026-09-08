from sqlalchemy import select

from app.db.models import Alert
from app.db.session import async_session_maker
from app.domain.alerts import AlertLevel


async def list_alerts() -> list[Alert]:
    async with async_session_maker() as session:
        result = await session.execute(select(Alert).order_by(Alert.created_at.desc()))
        return list(result.scalars().all())


async def create_alert(file_id: str, level: AlertLevel, message: str) -> Alert:
    alert = Alert(file_id=file_id, level=level, message=message)
    async with async_session_maker() as session:
        session.add(alert)
        await session.commit()
        await session.refresh(alert)
        return alert
