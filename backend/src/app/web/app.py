import logging
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager

from aiobotocore.session import AioSession
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import (
    DB_URL,
    S3_ACCESS_KEY_ID,
    S3_BUCKET,
    S3_CLIENT_CONFIG,
    S3_ENDPOINT_URL,
    S3_SECRET_ACCESS_KEY,
)
from app.db.database import Database
from app.repositories.alerts import AlertRepository
from app.repositories.files import FileRepository
from app.services.alerts import AlertService
from app.services.files import FileService
from app.storage.s3 import S3FileStorage
from app.web.errors import register_file_exception_handlers
from app.web.routers import alerts, files

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with AsyncExitStack() as resources:
        database = Database(DB_URL)
        resources.push_async_callback(database.close)
        session = AioSession()
        client = await resources.enter_async_context(
            session.create_client(
                "s3",
                endpoint_url=S3_ENDPOINT_URL,
                aws_access_key_id=S3_ACCESS_KEY_ID,
                aws_secret_access_key=S3_SECRET_ACCESS_KEY,
                config=S3_CLIENT_CONFIG,
            )
        )
        storage = S3FileStorage(client=client, bucket=S3_BUCKET)
        app.state.file_service = FileService(FileRepository(database.session_factory), storage)
        app.state.alert_service = AlertService(AlertRepository(database.session_factory))
        yield


def create_app() -> FastAPI:
    app = FastAPI(lifespan=lifespan)
    register_file_exception_handlers(app)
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
