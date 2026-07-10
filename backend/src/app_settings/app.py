from pydantic_settings import BaseSettings, SettingsConfigDict

from app_settings.constants import ENV_FILES


class AppSettings(BaseSettings):
    """General service settings."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    project_name: str = "fullstack-test-task"
    debug: bool = False
