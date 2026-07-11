from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация приложения из переменных окружения."""

    model_config = SettingsConfigDict(
        env_file=None,
        extra="ignore",
        case_sensitive=False,
    )

    postgres_user: str = Field(default="postgres", description="Пользователь PostgreSQL")
    postgres_password: str = Field(default="postgres", description="Пароль PostgreSQL")
    postgres_host: str = Field(default="backend-db", description="Хост PostgreSQL")
    postgres_db: str = Field(default="test", description="Имя БД")
    postgres_port: int = Field(
        default=5432,
        validation_alias="POSTGRES_PORT",
        description="Порт PostgreSQL",
    )
    pgport: int | None = Field(
        default=None,
        validation_alias="PGPORT",
        description="Legacy-порт PostgreSQL (имеет приоритет над POSTGRES_PORT)",
    )

    celery_broker_url: str = Field(
        default="redis://backend-redis:6379/0",
        validation_alias="CELERY_BROKER_URL",
        description="URL брокера Celery",
    )
    redis_url: str | None = Field(
        default=None,
        validation_alias="REDIS_URL",
        description="Альтернативный URL Redis (перекрывает CELERY_BROKER_URL)",
    )

    storage_dir: Path = Field(
        default=Path(__file__).resolve().parent.parent / "storage" / "files",
        validation_alias="STORAGE_DIR",
        description="Каталог локального файлового хранилища",
    )
    max_upload_bytes: int = Field(
        default=50 * 1024 * 1024,
        validation_alias="MAX_UPLOAD_BYTES",
        description="Максимальный размер upload в байтах",
    )
    log_level: str = Field(
        default="INFO",
        validation_alias="LOG_LEVEL",
        description="Уровень логирования",
    )
    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        validation_alias="CORS_ORIGINS",
        description="Список CORS origins через запятую",
    )
    scan_size_threshold_bytes: int = Field(
        default=10 * 1024 * 1024,
        description="Порог размера для suspicious scan",
    )
    metadata_text_read_limit: int = Field(
        default=2 * 1024 * 1024,
        description="Лимит чтения text/* при извлечении метаданных",
    )
    metadata_pdf_read_limit: int = Field(
        default=5 * 1024 * 1024,
        description="Лимит чтения PDF при извлечении метаданных",
    )
    worker_max_retries: int = Field(default=3, description="Максимум retry Celery-задачи")
    worker_retry_backoff_seconds: int = Field(
        default=5,
        description="Базовый backoff retry (экспоненциальный)",
    )

    @property
    def db_port(self) -> int:
        """Эффективный порт БД (PGPORT > POSTGRES_PORT)."""
        if self.pgport is not None:
            return self.pgport
        return self.postgres_port

    @property
    def database_url(self) -> str:
        """Async SQLAlchemy URL (postgresql+asyncpg)."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.db_port}/{self.postgres_db}"
        )

    @property
    def broker_url(self) -> str:
        """URL брокера Celery (REDIS_URL или CELERY_BROKER_URL)."""
        return self.redis_url or self.celery_broker_url

    @property
    def cors_origin_list(self) -> list[str]:
        """Список CORS origins."""
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    """Singleton-настройки процесса."""
    return Settings()
