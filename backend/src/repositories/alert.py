from sqlalchemy.ext.asyncio import AsyncSession

from models import Alert
from repositories.base import BaseRepository


class AlertRepository(BaseRepository):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Alert)
