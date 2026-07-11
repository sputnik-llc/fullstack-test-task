"""HTTP exception mapping tests via real domain raises on routes."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from src.errors import (
    AppError,
    EmptyUploadError,
    PayloadTooLargeError,
    ResourceNotFoundError,
    StorageIOError,
    ValidationDomainError,
)
from src.http_errors import register_exception_handlers


@pytest.fixture
def error_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/not-found")
    async def not_found() -> None:
        raise ResourceNotFoundError("missing")

    @app.get("/empty")
    async def empty() -> None:
        raise EmptyUploadError("File is empty")

    @app.get("/large")
    async def large() -> None:
        raise PayloadTooLargeError("too big")

    @app.get("/domain-422")
    async def domain_422() -> None:
        raise ValidationDomainError("bad title")

    @app.get("/storage")
    async def storage() -> None:
        raise StorageIOError("disk")

    @app.get("/app-error")
    async def app_error() -> None:
        raise AppError("generic")

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("secret internals")

    return app


@pytest.mark.asyncio
async def test_error_mapping_matrix(error_app: FastAPI) -> None:
    # raise_app_exceptions=False: generic Exception handler returns 500 JSON
    # instead of bubbling RuntimeError through ServerErrorMiddleware.
    transport = ASGITransport(app=error_app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        cases = [
            ("/not-found", 404, "missing"),
            ("/empty", 400, "File is empty"),
            ("/large", 413, "too big"),
            ("/domain-422", 422, "bad title"),
            ("/storage", 500, "Internal server error"),
            ("/app-error", 500, "Internal server error"),
            ("/boom", 500, "Internal server error"),
        ]
        for path, status, detail in cases:
            response = await client.get(path)
            assert response.status_code == status, f"{path}: {response.status_code} {response.text}"
            assert response.json()["detail"] == detail
            assert "secret" not in response.text
            assert "Traceback" not in response.text
