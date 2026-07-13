from pathlib import Path
from uuid import uuid4

import anyio
from fastapi import UploadFile

CHUNK_SIZE = 1024 * 1024


class FileStorage:
    def __init__(self, storage_dir: Path):
        self.storage_dir = storage_dir

    async def save_temp(self, upload_file: UploadFile) -> tuple[Path, int]:
        await anyio.to_thread.run_sync(
            lambda: self.storage_dir.mkdir(parents=True, exist_ok=True)
        )

        temp_path = self.storage_dir / f".{uuid4().hex}.tmp"
        size = 0

        try:
            async with await anyio.open_file(temp_path, "wb") as buffer:
                while chunk := await upload_file.read(CHUNK_SIZE):
                    await buffer.write(chunk)
                    size += len(chunk)
        except Exception:
            await self.cleanup_temp(temp_path)
            raise

        return temp_path, size

    async def promote(self, temp_path: Path, stored_name: str) -> Path:
        stored_path = self._path(stored_name)
        await anyio.to_thread.run_sync(temp_path.replace, stored_path)
        return stored_path

    async def get_path(self, stored_name: str) -> Path:
        path = self._path(stored_name)
        if not await self.exists(stored_name):
            raise FileNotFoundError(f"File not found: {stored_name}")
        return path

    async def exists(self, stored_name: str) -> bool:
        return await anyio.to_thread.run_sync(self._path(stored_name).exists)

    async def delete(self, stored_name: str) -> None:
        await anyio.to_thread.run_sync(
            lambda: self._path(stored_name).unlink(missing_ok=True)
        )

    async def cleanup_temp(self, temp_path: Path) -> None:
        await anyio.to_thread.run_sync(lambda: temp_path.unlink(missing_ok=True))

    async def read_text(self, stored_name: str) -> str:
        return await anyio.to_thread.run_sync(
            lambda: self._path(stored_name).read_text(
                encoding="utf-8",
                errors="ignore",
            )
        )

    async def read_bytes(self, stored_name: str) -> bytes:
        return await anyio.to_thread.run_sync(
            lambda: self._path(stored_name).read_bytes()
        )

    def _path(self, stored_name: str) -> Path:
        return self.storage_dir / stored_name