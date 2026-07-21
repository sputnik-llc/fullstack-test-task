from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from src.exceptions import EmptyFileUpload, FileNotFound, StoredFileMissing


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(FileNotFound)
    async def handle_file_not_found(request: Request, exc: FileNotFound) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "File not found"},
        )

    @app.exception_handler(StoredFileMissing)
    async def handle_stored_file_missing(request: Request, exc: StoredFileMissing) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "Stored file not found"},
        )

    @app.exception_handler(EmptyFileUpload)
    async def handle_empty_file_upload(request: Request, exc: EmptyFileUpload) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "File is empty"},
        )
