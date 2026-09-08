from fastapi import APIRouter, File, Form, UploadFile, status
from fastapi.responses import FileResponse

from app.services.files import (
    create_file, delete_file, get_file, get_file_path, list_files, update_file,
)
from app.web.schemas import FileItem, FileUpdate
from app.worker.tasks import scan_file_for_threats

router = APIRouter(prefix="/files")


@router.get("", response_model=list[FileItem])
async def list_files_view():
    return await list_files()


@router.post(
    "",
    response_model=FileItem,
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_409_CONFLICT: {"description": "A file with the same content already exists"}},
)
async def create_file_view(
    title: str = Form(...),
    file: UploadFile = File(...),
):
    file_item = await create_file(title=title, upload_file=file)
    scan_file_for_threats.delay(file_item.id)
    return file_item


@router.get("/{file_id}", response_model=FileItem)
async def get_file_view(file_id: str):
    return await get_file(file_id)


@router.patch("/{file_id}", response_model=FileItem)
async def update_file_view(
    file_id: str,
    payload: FileUpdate,
):
    return await update_file(file_id=file_id, title=payload.title)


@router.get("/{file_id}/download")
async def download_file(file_id: str):
    file_item, stored_path = await get_file_path(file_id)
    return FileResponse(
        path=stored_path,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file_view(file_id: str):
    await delete_file(file_id)
