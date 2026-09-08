from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import DB_URL, STORAGE_DIR
from app.db.database import Database
from app.repositories.alerts import AlertRepository
from app.repositories.files import FileRepository
from app.services.alerts import AlertService
from app.services.files import FileService
from app.storage.local import LocalFileStorage
from app.web.routers import alerts, files


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    database = Database(DB_URL)
    try:
        storage = LocalFileStorage(STORAGE_DIR)
        app.state.file_service = FileService(FileRepository(database.session_factory), storage)
        app.state.alert_service = AlertService(AlertRepository(database.session_factory))
        yield
    finally:
        await database.close()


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
    app.include_router(files.router)
    app.include_router(alerts.router)
    return app
