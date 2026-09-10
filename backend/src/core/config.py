from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # /backend


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR.parent / ".env.dev",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Postgres
    postgres_user: str
    postgres_password: str
    postgres_host: str
    postgres_db: str
    pgport: int = 5432

    # Worker
    redis_url: str = "redis://backend-redis:6379/0"
    broker_timeout_seconds: float = 2.0

    # Storage
    storage_dir: Path = BASE_DIR / "storage" / "files"
    max_upload_size: int = 100 * 1024 * 1024
    upload_chunk_size: int = 1024 * 1024

    # Scan rules
    suspicious_extensions: frozenset[str] = frozenset({".exe", ".bat", ".cmd", ".sh", ".js"})
    large_file_threshold: int = 10 * 1024 * 1024

    # API
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    @property
    def async_dsn(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.pgport}/{self.postgres_db}"
        )

    @property
    def sync_dsn(self) -> str:
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.pgport}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
