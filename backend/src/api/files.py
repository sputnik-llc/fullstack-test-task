from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile, status
from fastapi.responses import FileResponse

from src.api.deps import FileServiceDep, iter_upload_chunks
from src.api.schemas import FileItem, FileUpdate

router = APIRouter(prefix="/files", tags=["files"])


@router.get("", response_model=list[FileItem])
async def list_files(files: FileServiceDep):
    return await files.list()


@router.post("", response_model=FileItem, status_code=status.HTTP_201_CREATED)
async def upload_file(
    files: FileServiceDep,
    title: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
):
    return await files.upload(
        title=title,
        filename=file.filename,
        content_type=file.content_type,
        chunks=iter_upload_chunks(file),
    )


@router.get("/{file_id}", response_model=FileItem)
async def get_file(file_id: str, files: FileServiceDep):
    return await files.get(file_id)


@router.patch("/{file_id}", response_model=FileItem)
async def rename_file(file_id: str, payload: FileUpdate, files: FileServiceDep):
    return await files.rename(file_id=file_id, title=payload.title)


@router.get("/{file_id}/download")
async def download_file(file_id: str, files: FileServiceDep):
    file_item, stored_path = await files.get_download_target(file_id)
    return FileResponse(
        path=stored_path,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(file_id: str, files: FileServiceDep):
    await files.delete(file_id)
