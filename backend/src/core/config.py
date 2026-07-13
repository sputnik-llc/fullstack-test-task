import os
from pathlib import Path

from sqlalchemy import URL

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_STORAGE_DIR = BASE_DIR / "storage" / "files"


def require_env(name: str) -> str:
    value = os.environ.get(name)

    if not value:
        raise ValueError(f"Missing required environment variable: {name}")

    return value


def get_db_url() -> URL:
    return URL.create(
        drivername="postgresql+asyncpg",
        username=require_env("POSTGRES_USER"),
        password=require_env("POSTGRES_PASSWORD"),
        host=require_env("POSTGRES_HOST"),
        port=int(require_env("PGPORT")),
        database=require_env("POSTGRES_DB"),
    )


STORAGE_DIR = Path(os.environ.get("STORAGE_DIR", str(DEFAULT_STORAGE_DIR)))

CELERY_BROKER_URL = os.environ.get(
    "CELERY_BROKER_URL",
    os.environ.get("REDIS_URL", "redis://backend-redis:6379/0"),
)
