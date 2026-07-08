"""Map domain exceptions to HTTP responses at the API boundary."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.core.exceptions import (
    DomainError,
    EmptyFileError,
    FileTooLargeError,
    NotFoundError,
    StoredFileMissingError,
)

_STATUS: dict[type[DomainError], int] = {
    NotFoundError: 404,
    StoredFileMissingError: 404,
    EmptyFileError: 400,
    FileTooLargeError: 413,
}


def register_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def handle_domain_error(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=_STATUS.get(type(exc), 400),
            content={"detail": str(exc)},
        )
