"""Deprecated module kept only to avoid import surprises during transition.

Use use_cases / data / storage packages instead.
"""

from src.settings import get_settings

settings = get_settings()
STORAGE_DIR = settings.storage_dir
DB_URL = settings.database_url
