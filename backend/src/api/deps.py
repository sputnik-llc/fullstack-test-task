from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.core.database import get_session
from src.repositories import AlertRepository, FileRepository
from src.services import AlertService, FileService, StorageService

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_storage_service() -> StorageService:
    return StorageService(settings.storage_dir)


def get_file_service(
    session: SessionDep,
    storage: Annotated[StorageService, Depends(get_storage_service)],
) -> FileService:
    return FileService(session, FileRepository(session), storage)


def get_alert_service(session: SessionDep) -> AlertService:
    return AlertService(session, AlertRepository(session))


FileServiceDep = Annotated[FileService, Depends(get_file_service)]
AlertServiceDep = Annotated[AlertService, Depends(get_alert_service)]
