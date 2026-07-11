import shutil
from pathlib import Path
from fastapi import UploadFile
from src.config import settings


class StorageManager:
    def __init__(self, storage_dir: Path = settings.STORAGE_DIR):
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    async def save_file(self, upload_file: UploadFile, stored_name: str) -> int:
        stored_path = self.storage_dir / stored_name
        size = 0
        with stored_path.open("wb") as buffer:
            while chunk := await upload_file.read(settings.CHUNK_SIZE):
                buffer.write(chunk)
                size += len(chunk)
        return size

    def delete_file(self, stored_name: str) -> None:
        stored_path = self.storage_dir / stored_name
        if stored_path.exists():
            stored_path.unlink()

    def get_path(self, stored_name: str) -> Path:
        return self.storage_dir / stored_name


storage_manager = StorageManager()
