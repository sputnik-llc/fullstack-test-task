"""Application settings.

A single source of truth for configuration. Values are read from the
environment (the dev compose file injects them via ``env_file``) and fall back
to sane defaults, so the app also runs locally with a little ``export``-ing.
"""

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
    # Resolves to backend/storage/files, matching the original layout.
    storage_dir: Path = Path(__file__).resolve().parents[2] / "storage" / "files"

    # --- Limits & scan thresholds ------------------------------------------
    # Hard cap on a single upload. Enforced while streaming, so we never buffer
    # an oversized file in memory.
    max_upload_bytes: int = 50 * 1024 * 1024
    # Files above this size are flagged by the scanner.
    scan_size_threshold_bytes: int = 10 * 1024 * 1024
    # Never read more than this many bytes of a file for metadata extraction.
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
    """Cached settings instance; call ``get_settings.cache_clear()`` to reload."""
    return Settings()
