import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import init_settings
from src.api_v1 import main_router as v1
from src.storage import get_async_sessionmaker
from src.logger import init_logging


async def lifespan(app: FastAPI):
    app.state.settings.storage_dir.mkdir(parents=True, exist_ok=True)
    yield


def initapp():
    from .tasks import celery_app

    settings = init_settings()
    init_logging(settings)

    app = FastAPI(
        docs_url=f"/{settings.SERVICE_NAME}/docs",
        redoc_url=f"/{settings.SERVICE_NAME}/redocs",
        openapi_url=f"/{settings.SERVICE_NAME}/openapi.json",
        title=settings.SERVICE_NAME,
        lifespan=lifespan,
    )

    app.state.settings = settings
    app.state.sessionmaker = get_async_sessionmaker(settings.database, settings.SERVICE_NAME)
    app.state.celery = celery_app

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
    app.include_router(v1)
    logging.info(f'Service {settings.SERVICE_NAME} initialize.')

    return app


app = initapp()
