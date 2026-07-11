"""Application settings loaded from environment."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=None,
        extra="ignore",
        case_sensitive=False,
    )

    postgres_user: str = "postgres"
    postgres_password: str = "postgres"
    postgres_host: str = "backend-db"
    postgres_db: str = "test"
    postgres_port: int = Field(default=5432, validation_alias="POSTGRES_PORT")
    # Accept legacy PGPORT as well via model validator below
    pgport: int | None = Field(default=None, validation_alias="PGPORT")

    celery_broker_url: str = Field(
        default="redis://backend-redis:6379/0",
        validation_alias="CELERY_BROKER_URL",
    )
    redis_url: str | None = Field(default=None, validation_alias="REDIS_URL")

    storage_dir: Path = Field(
        default=Path(__file__).resolve().parent.parent / "storage" / "files",
        validation_alias="STORAGE_DIR",
    )
    max_upload_bytes: int = Field(default=50 * 1024 * 1024, validation_alias="MAX_UPLOAD_BYTES")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        validation_alias="CORS_ORIGINS",
    )
    scan_size_threshold_bytes: int = 10 * 1024 * 1024
    metadata_text_read_limit: int = 2 * 1024 * 1024
    metadata_pdf_read_limit: int = 5 * 1024 * 1024
    worker_max_retries: int = 3
    worker_retry_backoff_seconds: int = 5

    @property
    def db_port(self) -> int:
        if self.pgport is not None:
            return self.pgport
        return self.postgres_port

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.db_port}/{self.postgres_db}"
        )

    @property
    def broker_url(self) -> str:
        return self.redis_url or self.celery_broker_url

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
