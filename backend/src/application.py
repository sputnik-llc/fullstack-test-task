from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes_alerts import router as alerts_router
from src.api.routes_files import router as files_router
from src.api.routes_system import router as system_router
from src.db.session import dispose_engine, get_engine
from src.http_errors import register_exception_handlers
from src.logging_setup import configure_logging
from src.settings import get_settings
from src.storage.local import ensure_storage_dir

API_DESCRIPTION = """
API файлообменника: загрузка файлов, фоновая проверка и алерты.

### Контракт
- Публичные эндпоинты без токенов.
- `stored_name` не отдаётся в JSON-ответах.
- Фоновая обработка: scan → metadata → alert (одна Celery-задача).
"""


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Инициализация логирования, storage и engine; dispose при остановке."""
    configure_logging()
    settings = get_settings()
    ensure_storage_dir(settings=settings)
    get_engine()
    yield
    await dispose_engine()


def create_app() -> FastAPI:
    """Собрать FastAPI-приложение с CORS, handlers и роутерами."""
    settings = get_settings()
    app = FastAPI(
        title="File Exchange API",
        description=API_DESCRIPTION,
        version="1.0.0",
        lifespan=lifespan,
        contact={"name": "File Exchange"},
        openapi_tags=[
            {"name": "system", "description": "Служебные эндпоинты"},
            {"name": "files", "description": "CRUD и скачивание файлов"},
            {"name": "alerts", "description": "Лента алертов обработки"},
        ],
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)
    app.include_router(system_router)
    app.include_router(files_router)
    app.include_router(alerts_router)
    return app
