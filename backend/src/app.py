from typing import Annotated

from fastapi import FastAPI, File, Form, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from src.api.deps import AlertServiceDep, FileServiceDep, iter_upload_chunks
from src.core.exceptions import AppError, EmptyFile, FileNotFound, FileTooLarge, StoredBlobMissing
from src.schemas import AlertItem, FileItem, FileUpdate

ERROR_STATUS: dict[type[AppError], int] = {
    FileNotFound: status.HTTP_404_NOT_FOUND,
    StoredBlobMissing: status.HTTP_404_NOT_FOUND,
    EmptyFile: status.HTTP_400_BAD_REQUEST,
    FileTooLarge: status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
}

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


@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=ERROR_STATUS.get(type(exc), status.HTTP_500_INTERNAL_SERVER_ERROR),
        content={"detail": exc.detail},
    )


@app.get("/files", response_model=list[FileItem])
async def list_files_view(files: FileServiceDep):
    return await files.list()


@app.get("/alerts", response_model=list[AlertItem])
async def list_alerts_view(alerts: AlertServiceDep):
    return await alerts.list()


@app.post("/files", response_model=FileItem, status_code=201)
async def create_file_view(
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


@app.get("/files/{file_id}", response_model=FileItem)
async def get_file_view(file_id: str, files: FileServiceDep):
    return await files.get(file_id)


@app.patch("/files/{file_id}", response_model=FileItem)
async def update_file_view(file_id: str, payload: FileUpdate, files: FileServiceDep):
    return await files.rename(file_id=file_id, title=payload.title)


@app.get("/files/{file_id}/download")
async def download_file(file_id: str, files: FileServiceDep):
    file_item, stored_path = await files.get_download_target(file_id)
    return FileResponse(
        path=stored_path,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )


@app.delete("/files/{file_id}", status_code=204)
async def delete_file_view(file_id: str, files: FileServiceDep):
    await files.delete(file_id)
