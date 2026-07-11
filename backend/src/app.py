from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api import alerts, files, health
from src.core.database import engine
from src.exceptions import EmptyFile, FileNotFound, StoredFileMissing


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Dispose the engine's connection pool on shutdown."""
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(lifespan=lifespan)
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
    _register_exception_handlers(app)
    app.include_router(files.router)
    app.include_router(alerts.router)
    app.include_router(health.router)
    return app


def _register_exception_handlers(app: FastAPI) -> None:
    """Map transport-agnostic domain errors to their HTTP responses.

    Keeps the original status codes and detail messages intact while the
    service layer stays free of HTTP concerns.
    """

    @app.exception_handler(FileNotFound)
    async def _file_not_found(request: Request, exc: FileNotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": "File not found"})

    @app.exception_handler(StoredFileMissing)
    async def _stored_missing(request: Request, exc: StoredFileMissing) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": "Stored file not found"})

    @app.exception_handler(EmptyFile)
    async def _empty_file(request: Request, exc: EmptyFile) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": "File is empty"})


app = create_app()
