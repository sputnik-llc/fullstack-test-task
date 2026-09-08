import os
from pathlib import Path

# Run commands from backend/ or set STORAGE_DIR to an absolute shared directory.
STORAGE_DIR = Path(os.environ.get("STORAGE_DIR", "storage/files")).resolve()
DB_URL = (
    f"postgresql+asyncpg://{os.environ.get('POSTGRES_USER')}:"
    f"{os.environ.get('POSTGRES_PASSWORD')}@{os.environ.get('POSTGRES_HOST')}:"
    f"{os.environ.get('PGPORT')}/{os.environ.get('POSTGRES_DB')}"
)
REDIS_URL = os.environ.get("REDIS_URL", "redis://backend-redis:6379/0")
