import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = BASE_DIR / "storage" / "files"

DB_URL = (
    f"postgresql+asyncpg://{os.environ.get('POSTGRES_USER')}:"
    f"{os.environ.get('POSTGRES_PASSWORD')}@{os.environ.get('POSTGRES_HOST')}:"
    f"{os.environ.get('PGPORT')}/{os.environ.get('POSTGRES_DB')}"
)

CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://backend-redis:6379/0")

CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

SUSPICIOUS_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".js"}
MAX_CLEAN_FILE_SIZE = 10 * 1024 * 1024
