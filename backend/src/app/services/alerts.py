from app.db.models import Alert
from app.db.session import async_session_maker
from app.repositories.alerts import AlertRepository


async def list_alerts() -> list[Alert]:
    return await AlertRepository(async_session_maker).list()
