import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette import status

from src.errors import (
    AppError,
    EmptyUploadError,
    PayloadTooLargeError,
    ResourceNotFoundError,
    StorageIOError,
    ValidationDomainError,
)

logger = logging.getLogger(__name__)


def _json_safe_validation_errors(errors: list) -> list:
    """Make RequestValidationError.errors() JSON-serializable."""
    safe: list = []
    for err in errors:
        item = dict(err)
        ctx = item.get("ctx")
        if isinstance(ctx, dict):
            item["ctx"] = {
                key: (str(value) if isinstance(value, BaseException) else value)
                for key, value in ctx.items()
            }
        safe.append(item)
    return safe


def register_exception_handlers(app: FastAPI) -> None:
    """Зарегистрировать маппинг доменных ошибок в HTTP-ответы."""

    @app.exception_handler(ResourceNotFoundError)
    async def not_found_handler(_: Request, exc: ResourceNotFoundError) -> JSONResponse:
        logger.warning("not_found detail=%s", exc.message)
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": exc.message},
        )

    @app.exception_handler(EmptyUploadError)
    async def empty_upload_handler(_: Request, exc: EmptyUploadError) -> JSONResponse:
        logger.warning("empty_upload detail=%s", exc.message)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": exc.message},
        )

    @app.exception_handler(PayloadTooLargeError)
    async def payload_handler(_: Request, exc: PayloadTooLargeError) -> JSONResponse:
        logger.warning("payload_too_large detail=%s", exc.message)
        return JSONResponse(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            content={"detail": exc.message},
        )

    @app.exception_handler(ValidationDomainError)
    async def validation_domain_handler(_: Request, exc: ValidationDomainError) -> JSONResponse:
        logger.warning("validation_domain detail=%s", exc.message)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": exc.message},
        )

    @app.exception_handler(StorageIOError)
    async def storage_handler(_: Request, exc: StorageIOError) -> JSONResponse:
        logger.error("storage_io detail=%s", exc.message, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        logger.error("app_error detail=%s", exc.message, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        logger.warning("request_validation errors=%s", exc.errors())
        # Pydantic may put Exception instances into error ctx; stringify them.
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": jsonable_encoder(_json_safe_validation_errors(exc.errors()))},
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "unhandled_exception type=%s reason=%s",
            type(exc).__name__,
            exc,
            exc_info=True,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )
