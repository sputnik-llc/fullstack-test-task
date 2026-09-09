from fastapi import APIRouter, File, Form, Query, UploadFile, status

from app.domain.pagination import DEFAULT_FILE_PAGE_SIZE, MAX_FILE_PAGE_SIZE
from app.web.dependencies import FileServiceDependency
from app.web.pagination import decode_file_cursor, encode_file_cursor
from app.web.responses import FileDownloadResponse
from app.web.schemas import FileItem, FilePageResponse, FileUpdate
from app.worker.tasks import process_file

router = APIRouter(prefix="/files")


@router.get("", response_model=FilePageResponse)
async def list_files_view(
    service: FileServiceDependency,
    limit: int = Query(default=DEFAULT_FILE_PAGE_SIZE, ge=1, le=MAX_FILE_PAGE_SIZE),
    cursor: str | None = Query(default=None, max_length=512),
):
    page = await service.list_files(limit=limit, cursor=decode_file_cursor(cursor))
    return {"items": page.items, "next_cursor": encode_file_cursor(page.next_cursor)}


@router.post(
    "",
    response_model=FileItem,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {"description": "A file with the same content already exists"}
    },
)
async def create_file_view(
    service: FileServiceDependency,
    title: str = Form(...),
    file: UploadFile = File(...),
):
    file_item = await service.create_file(
        title=title,
        original_name=file.filename,
        mime_type=file.content_type,
        content=await file.read(),
    )
    process_file.delay(file_item.id)
    return file_item


@router.get("/{file_id}", response_model=FileItem)
async def get_file_view(file_id: str, service: FileServiceDependency):
    return await service.get_file(file_id)


@router.patch("/{file_id}", response_model=FileItem)
async def update_file_view(
    file_id: str,
    payload: FileUpdate,
    service: FileServiceDependency,
):
    return await service.update_file(file_id=file_id, title=payload.title)


@router.get("/{file_id}/download")
async def download_file(file_id: str, service: FileServiceDependency):
    file_item, stream = await service.open_file(file_id)
    return FileDownloadResponse(
        stream=stream,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file_view(file_id: str, service: FileServiceDependency):
    await service.delete_file(file_id)
