from pydantic_settings import BaseSettings, SettingsConfigDict

from app_settings.constants import ENV_FILES


class CelerySettings(BaseSettings):
    """Read Celery broker/backend from CELERY_* env vars."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILES,
        env_file_encoding="utf-8",
        env_prefix="CELERY_",
        extra="ignore",
    )

    broker_url: str = "redis://backend-redis:6379/0"
    result_backend: str = "redis://backend-redis:6379/0"
