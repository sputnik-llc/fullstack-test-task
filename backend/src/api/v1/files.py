from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile, status
from fastapi.responses import FileResponse

from src.api.deps import MaxUploadBytes, ScanEnqueueDep, SessionDep, StorageDep
from src.db.models import StoredFile
from src.schemas.files import FileItem, FileUpdate
from src.services import file_service

router = APIRouter(prefix="/files", tags=["files"])


@router.get("", response_model=list[FileItem])
async def list_files(session: SessionDep) -> list[StoredFile]:
    return await file_service.list_files(session)


@router.post("", response_model=FileItem, status_code=status.HTTP_201_CREATED)
async def create_file(
    session: SessionDep,
    storage: StorageDep,
    enqueue: ScanEnqueueDep,
    max_bytes: MaxUploadBytes,
    title: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
) -> StoredFile:
    return await file_service.create_file(
        session,
        storage,
        title=title,
        upload_file=file,
        max_bytes=max_bytes,
        enqueue_scan=enqueue,
    )


@router.get("/{file_id}", response_model=FileItem)
async def get_file(file_id: str, session: SessionDep) -> StoredFile:
    return await file_service.get_file(session, file_id)


@router.patch("/{file_id}", response_model=FileItem)
async def update_file(file_id: str, session: SessionDep, payload: FileUpdate) -> StoredFile:
    return await file_service.update_file(session, file_id, payload.title)


@router.get("/{file_id}/download")
async def download_file(file_id: str, session: SessionDep, storage: StorageDep) -> FileResponse:
    file_item, stored_path = await file_service.get_download(session, storage, file_id)
    return FileResponse(
        path=stored_path,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(file_id: str, session: SessionDep, storage: StorageDep) -> None:
    await file_service.delete_file(session, storage, file_id)
