from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.alerts.repository import AlertRepository
from src.core.config import STORAGE_DIR
from src.core.database import get_session
from src.files.repository import FileRepository
from src.files.service import FileService
from src.files.storage import FileStorage


def get_file_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> FileService:
    return FileService(
        session=session,
        repository=FileRepository(session),
        storage=FileStorage(STORAGE_DIR),
    )


def get_alert_repository(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AlertRepository:
    return AlertRepository(session)
