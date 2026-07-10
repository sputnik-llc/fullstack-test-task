from pathlib import Path

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app_settings.constants import BACKEND_DIR, ENV_FILES


class StorageSettings(BaseSettings):
    """Where uploaded files are stored on disk."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILES,
        env_file_encoding="utf-8",
        env_prefix="STORAGE_",
        extra="ignore",
    )

    base_dir: Path = BACKEND_DIR
    files_subdir: str = "storage/files"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def files_dir(self) -> Path:
        """Absolute directory that holds the stored files."""
        return self.base_dir / self.files_subdir

    def ensure_dirs(self) -> None:
        """Create the storage directories if they do not exist yet."""
        self.files_dir.mkdir(parents=True, exist_ok=True)
