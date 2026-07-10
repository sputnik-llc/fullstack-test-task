from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_session
from services.api.files.schemas import FileItem, FileUpdate
from services.api.files.services.create_file import CreateFileService
from services.api.files.services.delete_file import DeleteFileService
from services.api.files.services.download_file import DownloadFileService
from services.api.files.services.get_file import GetFileService
from services.api.files.services.list_files import ListFilesService
from services.api.files.services.update_file import UpdateFileService

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{file_id}", response_model=FileItem)
async def get_file_view(
    file_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> FileItem:
    service = GetFileService(session=session)
    return await service.execute(file_id=file_id)


@router.get("/{file_id}/download")
async def download_file_view(
    file_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> FileResponse:
    service = DownloadFileService(session=session)
    file_item, stored_path = await service.execute(file_id=file_id)
    return FileResponse(
        path=stored_path,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )


@router.get("", response_model=list[FileItem])
async def list_files_view(
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> list[FileItem]:
    service = ListFilesService(session=session)
    return await service.execute(limit=limit, offset=offset)


@router.post("", response_model=FileItem, status_code=201)
async def create_file_view(
    session: Annotated[AsyncSession, Depends(get_session)],
    title: str = Form(...),
    file: UploadFile = File(...),
) -> FileItem:
    service = CreateFileService(session=session)
    return await service.execute(title=title, upload_file=file)


@router.patch("/{file_id}", response_model=FileItem)
async def update_file_view(
    file_id: str,
    payload: FileUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> FileItem:
    service = UpdateFileService(session=session)
    return await service.execute(file_id=file_id, title=payload.title)


@router.delete("/{file_id}", status_code=204)
async def delete_file_view(
    file_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    service = DeleteFileService(session=session)
    await service.execute(file_id=file_id)
