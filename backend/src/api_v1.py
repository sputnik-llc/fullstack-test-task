from uuid import UUID
from fastapi import APIRouter, Depends, BackgroundTasks
from fastapi import File, Form, UploadFile
from fastapi.responses import FileResponse
from src.schemas import AlertItem, FileItem, FileUpdateRequest, FileCreateRequest, ErrResponse
from src.services import FileService, ListAlertService

files_router = APIRouter(prefix="/files", tags=["files"])


@files_router.get("/", status_code=200, description="Get files from db by ordered create date")
async def list_files_view(service: FileService = Depends()) -> list[FileItem]:
    return await service.list()


@files_router.get("/{file_id}", status_code=200, description="Get file by id", responses={
    404: {"model": ErrResponse, "description": "file not found"}
})
async def get_file_view(file_id: UUID, service: FileService = Depends()) -> FileItem:
    return await service.get(file_id)


@files_router.post("/", status_code=201)
async def create_file_view(
    background_tasks: BackgroundTasks,
    title: str = Form(...),
    file: UploadFile = File(..., examples=["ЧитыДляКс"]),
    service: FileService = Depends(),
) -> FileItem:
    from .tasks import scan_file_for_threats

    payload = FileCreateRequest(title=title)
    res = await service.create(payload=payload, file=file)
    background_tasks.add_task(scan_file_for_threats.delay, res.id)

    return res


@files_router.patch("/{file_id}", status_code=200, description="update title file by id", responses={
    404: {"model": ErrResponse, "description": "file not found"}
})
async def update_file_view(
    file_id: UUID,
    payload: FileUpdateRequest,
    service: FileService = Depends(),
) -> FileItem:
    return await service.update(file_id=file_id, payload=payload)


@files_router.get("/{file_id}/download", status_code=200, description="Download file by id", responses={
    404: {"model": ErrResponse, "description": "file not found"}
})
async def download_file(file_id: UUID, service: FileService = Depends()) -> FileResponse:
    return await service.download(file_id)


@files_router.delete("/{file_id}", status_code=204, description="Delete file by id", responses={
    404: {"model": ErrResponse, "description": "file not found"}
})
async def delete_file_view(file_id: UUID, service: FileService = Depends()) -> None:
    await service.delete(file_id)


alerts_router = APIRouter(prefix="/alerts", tags=["alerts"])


@alerts_router.get("/alerts", description="Get files from db by ordered create date")
async def list_alerts_view(service: ListAlertService = Depends()) -> list[AlertItem]:
    return await service.execute()

main_router = APIRouter(tags=["v1"])
main_router.include_router(files_router)
main_router.include_router(alerts_router)
