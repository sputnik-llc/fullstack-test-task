from functools import lru_cache

from src.core.config import settings
from src.storage.base import FileStorage
from src.storage.local import LocalFileStorage


@lru_cache
def get_storage() -> FileStorage:
    return LocalFileStorage(settings.storage_dir)
