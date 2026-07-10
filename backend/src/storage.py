from pathlib import Path

import anyio
from fastapi import UploadFile

BASE_DIR = Path(__file__).resolve().parent.parent
CHUNK_SIZE = 1024 * 1024  # 1 MiB


class FileStorage:
    """Filesystem storage with non-blocking, streaming I/O.

    All disk operations either stream in chunks or run in a worker thread,
    so they never block the event loop.
    """

    def __init__(self, base_dir: Path) -> None:
        self._base_dir = base_dir
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def path(self, stored_name: str) -> Path:
        return self._base_dir / stored_name

    async def save(self, upload_file: UploadFile, stored_name: str) -> int:
        """Stream the upload to disk in chunks; return bytes written."""
        dest = self.path(stored_name)
        size = 0
        async with await anyio.open_file(dest, "wb") as buffer:
            while chunk := await upload_file.read(CHUNK_SIZE):
                await buffer.write(chunk)
                size += len(chunk)
        return size

    async def exists(self, stored_name: str) -> bool:
        return await anyio.to_thread.run_sync(self.path(stored_name).exists)

    async def delete(self, stored_name: str) -> None:
        def _unlink() -> None:
            path = self.path(stored_name)
            if path.exists():
                path.unlink()

        await anyio.to_thread.run_sync(_unlink)

    async def read_text(self, stored_name: str) -> str:
        def _read() -> str:
            return self.path(stored_name).read_text(encoding="utf-8", errors="ignore")

        return await anyio.to_thread.run_sync(_read)

    async def read_bytes(self, stored_name: str) -> bytes:
        return await anyio.to_thread.run_sync(self.path(stored_name).read_bytes)


file_storage = FileStorage(BASE_DIR / "storage" / "files")
