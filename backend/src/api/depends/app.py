from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from commons.email_client import EmailClient
from commons.storage import MinioStorage
from constants.errors import ErrorCodes
from models import StoredFile
from repositories.alert import AlertRepository
from repositories.file import FileRepository
from services.file import FileService
from src.databases.pg import get_async_session


def get_storage() -> MinioStorage:
    return MinioStorage()


StorageDepends = Annotated[MinioStorage, Depends(get_storage)]


def get_email_client() -> EmailClient:
    return EmailClient()


EmailClientDepends = Annotated[EmailClient, Depends(get_email_client)]


async def get_db_connection() -> AsyncIterator[AsyncSession]:
    async for session in get_async_session():
        yield session


Session = Annotated[AsyncSession, Depends(get_db_connection)]


def get_file_reposiotry(session: Session) -> FileRepository:
    return FileRepository(session=session)


FileRepositoryDepends = Annotated[FileRepository, Depends(get_file_reposiotry)]


def get_alert_repository(session: Session) -> AlertRepository:
    return AlertRepository(session=session)


AlertRepositoryDepends = Annotated[
    AlertRepository, Depends(get_alert_repository)
]


def get_file_service(
    repository: FileRepositoryDepends,
    storage: StorageDepends,
    alert_reposiotry: AlertRepositoryDepends,
    email_client: EmailClientDepends,
) -> FileService:
    return FileService(
        repository=repository,
        storage=storage,
        alert_reposiotry=alert_reposiotry,
        email_client=email_client,
    )


FileServiceDepends = Annotated[FileService, Depends(get_file_service)]


async def get_file(
    file_id: int, repository: FileRepositoryDepends
) -> StoredFile:
    if found_file := await repository.get_by_id(obj_id=file_id):
        return found_file

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=ErrorCodes.FILE_NOT_FOUND.value,
    )


FileDepends = Annotated[StoredFile, Depends(get_file)]
