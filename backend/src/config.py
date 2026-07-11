from collections.abc import Mapping
from pathlib import Path
from functools import cached_property

from fastapi import Request

from pydantic import AliasGenerator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine.url import URL


class Database(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        alias_generator=AliasGenerator(validation_alias=lambda field_name: f"POSTGRES_{field_name}")
    )

    TYPE: str = "postgresql+asyncpg"
    USER: str
    PASSWORD: str
    HOST: str
    PORT: int = 5432
    DB: str
    QUERY: Mapping[str, str] = {}

    POOL_PRE_PING: bool = True
    EXPIRE_ON_COMMIT: bool = False
    AUTOCOMMIT: bool = False
    AUTOFLUSH: bool = False
    POOL_RECYCLE: int = 3600
    POOL_SIZE: int = 5
    MAX_OVERFLOW: int = 10

    BIND_FROM_CSV: bool = False

    def build_url(self) -> URL:
        return URL.create(
            drivername=self.TYPE,
            username=self.USER,
            password=self.PASSWORD,
            host=self.HOST,
            port=self.PORT,
            database=self.DB,
            query=self.QUERY,
        )

    def build_dsn(self) -> str:
        return self.build_url().render_as_string(hide_password=False)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database: Database = Field(default_factory=Database)

    SERVICE_NAME: str = "backend"
    SERVICE_HOST: str = "0.0.0.0"
    SERVICE_PORT: int = 8000
    SERVICE_WORKERS: int = 4

    CELERY_BROKER_URL: str

    LOG_LEVEL: str = "DEBUG"

    @cached_property
    def storage_dir(self) -> Path:
        BASE_DIR = Path(__file__).resolve().parent.parent
        return BASE_DIR / "storage" / "files"


def init_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


def get_settings(request: Request) -> Settings:
    app = request.app
    return app.state.settings
