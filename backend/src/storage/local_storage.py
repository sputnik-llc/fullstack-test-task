"""Local filesystem storage.

A small, swap-friendly abstraction: the service layer talks to ``LocalStorage``
rather than to ``pathlib`` directly, so the backend (S3, GCS, ...) could be
dropped in without touching business logic.

``save_upload`` streams the request body to disk in fixed-size chunks and
aborts the moment the size cap is exceeded, so we never hold a whole file in
memory (the old code did ``await upload_file.read()``).
"""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from src.core.exceptions import EmptyFileError, FileTooLargeError

# Stream in 1 MiB chunks — small enough to keep memory flat regardless of file
# size, large enough to avoid per-chunk overhead.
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
        """Persist ``upload`` to disk, returning ``(stored_name, size_bytes)``.

        Raises ``EmptyFileError`` if the upload has no content and
        ``FileTooLargeError`` if it exceeds ``max_bytes``; the partial file is
        removed in either case.
        """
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
            # Roll back the partial write on any failure (size cap, IO, ...).
            dest.unlink(missing_ok=True)
            raise
