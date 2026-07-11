from fastapi import FastAPI, HTTPException, Depends, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette import status
from sqlalchemy.ext.asyncio import AsyncSession

from src.schemas import AlertItem, FileItem, FileUpdate
from src.repository import FileRepository, AlertRepository
from src.service import FileService
from src.database import get_async_session
from src.tasks import scan_file_for_threats

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def get_file_service(session: AsyncSession = Depends(get_async_session)) -> FileService:
    file_repo = FileRepository(session)
    alert_repo = AlertRepository(session)
    return FileService(file_repo, alert_repo)


@app.get("/files", response_model=list[FileItem])
async def list_files_view(service: FileService = Depends(get_file_service)):
    return await service.list_files()


@app.get("/alerts", response_model=list[AlertItem])
async def list_alerts_view(service: FileService = Depends(get_file_service)):
    return await service.list_alerts()


@app.post("/files", response_model=FileItem, status_code=status.HTTP_201_CREATED)
async def create_file_view(
    title: str = Form(...),
    file: UploadFile = File(...),
    service: FileService = Depends(get_file_service),
):
    if file.size == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")
    
    file_item = await service.create_file(title=title, upload_file=file)
    scan_file_for_threats.delay(file_item.id)
    return file_item


@app.get("/files/{file_id}", response_model=FileItem)
async def get_file_view(file_id: str, service: FileService = Depends(get_file_service)):
    file_item = await service.get_file(file_id)
    if not file_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return file_item


@app.patch("/files/{file_id}", response_model=FileItem)
async def update_file_view(
    file_id: str,
    payload: FileUpdate,
    service: FileService = Depends(get_file_service),
):
    file_item = await service.update_file(file_id=file_id, title=payload.title)
    if not file_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return file_item


@app.get("/files/{file_id}/download")
async def download_file(file_id: str, service: FileService = Depends(get_file_service)):
    result = await service.get_file_path(file_id)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File or stored content not found")
    
    file_item, stored_path = result
    return FileResponse(
        path=stored_path,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )


@app.delete("/files/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file_view(file_id: str, service: FileService = Depends(get_file_service)):
    success = await service.delete_file(file_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
