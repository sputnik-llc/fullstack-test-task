from sqlalchemy import select

from src.db import async_session_maker
from src.models import Alert


async def list_alerts() -> list[Alert]:
    async with async_session_maker() as session:
        result = await session.execute(select(Alert).order_by(Alert.created_at.desc()))
        return result.scalars().all()
