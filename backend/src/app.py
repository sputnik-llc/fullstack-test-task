from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.alerts import router as alerts_router
from src.api.files import router as files_router
from src.core.database import engine
from src.core.errors import EmptyFile, FileNotFound, StoredFileMissing


@asynccontextmanager
async def lifespan(app: FastAPI):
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

    @app.exception_handler(FileNotFound)
    async def file_not_found_handler(_, __):
        return JSONResponse(status_code=404, content={"detail": "File not found"})

    @app.exception_handler(EmptyFile)
    async def empty_file_handler(_, __):
        return JSONResponse(status_code=400, content={"detail": "File is empty"})

    @app.exception_handler(StoredFileMissing)
    async def stored_file_missing_handler(_, __):
        return JSONResponse(status_code=404, content={"detail": "Stored file not found"})

    app.include_router(files_router)
    app.include_router(alerts_router)

    return app


app = create_app()