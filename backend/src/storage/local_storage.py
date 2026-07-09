from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from src.core.exceptions import EmptyFileError, FileTooLargeError

CHUNK_SIZE = 1024 * 1024


class LocalStorage:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def path_for(self, stored_name: str) -> Path:
        return self.base_dir / stored_name

    def exists(self, stored_name: str) -> bool:
        return self.path_for(stored_name).exists()

    def delete(self, stored_name: str) -> None:
        self.path_for(stored_name).unlink(missing_ok=True)

    async def save_upload(self, upload: UploadFile, *, max_bytes: int) -> tuple[str, int]:
        stored_name = f"{uuid4()}{Path(upload.filename or '').suffix}"
        dest = self.path_for(stored_name)
        size = 0

        try:
            with dest.open("wb") as buffer:
                while True:
                    chunk = await upload.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > max_bytes:
                        raise FileTooLargeError(max_bytes)
                    buffer.write(chunk)
            if size == 0:
                raise EmptyFileError("Uploaded file is empty")
            return stored_name, size
        except Exception:
            dest.unlink(missing_ok=True)
            raise
