from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.services.alert import AlertService
from src.services.file import FileService
from src.storage import file_storage

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_file_service(session: SessionDep) -> FileService:
    return FileService(session, file_storage)


def get_alert_service(session: SessionDep) -> AlertService:
    return AlertService(session)


FileServiceDep = Annotated[FileService, Depends(get_file_service)]
AlertServiceDep = Annotated[AlertService, Depends(get_alert_service)]
