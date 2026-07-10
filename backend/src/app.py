from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from celery import Celery
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app_settings import settings
from services.api.alerts.routes import router as alerts_router
from services.api.files.routes import router as files_router

celery_app = Celery(
    "file_tasks",
    broker=settings.celery.broker_url,
    backend=settings.celery.result_backend,
    include=[
        "services.celery.process_file",
    ],
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.celery_app = celery_app
    yield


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

app.include_router(alerts_router)
app.include_router(files_router)
