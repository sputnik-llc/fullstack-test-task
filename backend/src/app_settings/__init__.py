from functools import lru_cache
from typing import Any, override

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app_settings.app import AppSettings
from app_settings.celery import CelerySettings
from app_settings.constants import ENV_FILES
from app_settings.database import DatabaseSettings
from app_settings.storage import StorageSettings

__all__ = ["settings"]


class Settings(BaseSettings):
    """Application settings grouped by domain."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app: AppSettings = Field(default_factory=AppSettings)
    db: DatabaseSettings = Field(default_factory=lambda: DatabaseSettings())
    storage: StorageSettings = Field(default_factory=StorageSettings)
    celery: CelerySettings = Field(default_factory=CelerySettings)

    @property
    def project_name(self) -> str:
        """Application name used by FastAPI."""
        return self.app.project_name

    @property
    def debug(self) -> bool:
        """Whether debug mode is enabled."""
        return self.app.debug

    @override
    def model_post_init(self, __context: Any) -> None:
        self.storage.ensure_dirs()


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings singleton."""
    return Settings()


settings = get_settings()
