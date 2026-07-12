from sqlalchemy.ext.asyncio import AsyncSession

from models import StoredFile
from repositories.base import BaseRepository


class FileRepository(BaseRepository):
    def __init__(self, session: AsyncSession):
        super().__init__(session, StoredFile)
