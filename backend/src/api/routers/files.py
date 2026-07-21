from fastapi import APIRouter, File, Form, UploadFile, status
from fastapi.responses import FileResponse

from src.api.deps import FileServiceDep
from src.schemas import FileItem, FileUpdate
from src.tasks import scan_file_for_threats

router = APIRouter(prefix="/files", tags=["files"])


@router.get("", response_model=list[FileItem])
async def list_files(service: FileServiceDep):
    return await service.list()


@router.post("", response_model=FileItem, status_code=status.HTTP_201_CREATED)
async def create_file(
    service: FileServiceDep,
    title: str = Form(...),
    file: UploadFile = File(...),
):
    stored = await service.create(title=title, upload_file=file)
    scan_file_for_threats.delay(stored.id)
    return stored


@router.get("/{file_id}", response_model=FileItem)
async def get_file(file_id: str, service: FileServiceDep):
    return await service.get(file_id)


@router.patch("/{file_id}", response_model=FileItem)
async def update_file(file_id: str, payload: FileUpdate, service: FileServiceDep):
    return await service.update(file_id=file_id, title=payload.title)


@router.get("/{file_id}/download")
async def download_file(file_id: str, service: FileServiceDep):
    stored, path = await service.resolve_download(file_id)
    return FileResponse(
        path=path,
        media_type=stored.mime_type,
        filename=stored.original_name,
    )


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(file_id: str, service: FileServiceDep):
    await service.delete(file_id)
