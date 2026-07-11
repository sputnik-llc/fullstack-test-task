from src.settings import get_settings

settings = get_settings()
STORAGE_DIR = settings.storage_dir
DB_URL = settings.database_url
