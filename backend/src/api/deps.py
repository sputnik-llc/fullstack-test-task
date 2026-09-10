import logging
from collections.abc import AsyncIterator
from typing import Annotated

import anyio.to_thread
from fastapi import Depends, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.db.session import get_session
from src.services.alert_service import AlertService
from src.services.file_service import FileService, ProcessingDispatcher
from src.storage.base import FileStorage
from src.storage.provider import get_storage
from src.worker.pipeline import build_processing_chain

logger = logging.getLogger(__name__)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def _enqueue(file_id: str) -> None:
    build_processing_chain(file_id).apply_async(retry=False)


async def dispatch_processing(file_id: str) -> None:
    try:
        await anyio.to_thread.run_sync(_enqueue, file_id)
    except Exception:
        logger.exception("Не удалось поставить файл %s в очередь обработки", file_id)


async def iter_upload_chunks(upload_file: UploadFile) -> AsyncIterator[bytes]:
    while chunk := await upload_file.read(settings.upload_chunk_size):
        yield chunk


def get_dispatcher() -> ProcessingDispatcher:
    return dispatch_processing


def get_file_service(
    session: SessionDep,
    storage: Annotated[FileStorage, Depends(get_storage)],
    dispatch: Annotated[ProcessingDispatcher, Depends(get_dispatcher)],
) -> FileService:
    return FileService(session=session, storage=storage, dispatch=dispatch)


def get_alert_service(session: SessionDep) -> AlertService:
    return AlertService(session=session)


FileServiceDep = Annotated[FileService, Depends(get_file_service)]
AlertServiceDep = Annotated[AlertService, Depends(get_alert_service)]
