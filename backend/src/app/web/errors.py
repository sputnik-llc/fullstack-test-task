from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.domain.errors import EmptyFile, FileAlreadyExists, FileNotFound, StoredFileMissing


def register_file_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(FileNotFound)
    async def file_not_found(request: Request, error: FileNotFound) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND, content={"detail": "File not found"}
        )

    @app.exception_handler(EmptyFile)
    async def empty_file(request: Request, error: EmptyFile) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST, content={"detail": "File is empty"}
        )

    @app.exception_handler(FileAlreadyExists)
    async def file_already_exists(request: Request, error: FileAlreadyExists) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": {"code": "file_already_exists", "message": "File already exists"}},
        )

    @app.exception_handler(StoredFileMissing)
    async def stored_file_missing(request: Request, error: StoredFileMissing) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND, content={"detail": "Stored file not found"}
        )
