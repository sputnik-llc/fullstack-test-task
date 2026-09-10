from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from src.core.exceptions import AppError, EmptyFile, FileNotFound, FileTooLarge, StoredBlobMissing

ERROR_STATUS: dict[type[AppError], int] = {
    FileNotFound: status.HTTP_404_NOT_FOUND,
    StoredBlobMissing: status.HTTP_404_NOT_FOUND,
    EmptyFile: status.HTTP_400_BAD_REQUEST,
    FileTooLarge: status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
}


async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=ERROR_STATUS.get(type(exc), status.HTTP_500_INTERNAL_SERVER_ERROR),
        content={"detail": exc.detail},
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
