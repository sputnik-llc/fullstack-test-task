from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", case_sensitive=False)

    # --- Postgres -----------------------------------------------------------
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"
    postgres_db: str = "test"
    postgres_host: str = "backend-db"
    pgport: int = 5432

    # --- Celery / Redis -----------------------------------------------------
    celery_broker_url: str = "redis://backend-redis:6379/0"
    celery_result_backend: str = "redis://backend-redis:6379/0"

    # --- Local file storage -------------------------------------------------
    storage_dir: Path = Path(__file__).resolve().parents[2] / "storage" / "files"

    # --- Limits & scan thresholds ------------------------------------------
    max_upload_bytes: int = 50 * 1024 * 1024
    scan_size_threshold_bytes: int = 10 * 1024 * 1024
    metadata_read_limit_bytes: int = 5 * 1024 * 1024

    # --- CORS ---------------------------------------------------------------
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    @property
    def db_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.pgport}/{self.postgres_db}"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
