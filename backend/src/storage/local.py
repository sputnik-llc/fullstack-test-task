import os
from collections.abc import AsyncIterator
from pathlib import Path

from anyio import open_file


class LocalFileStorage:
    """Хранилище на локальной ФС."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._tmp = root.parent / "tmp"
        self._root.mkdir(parents=True, exist_ok=True)
        self._tmp.mkdir(parents=True, exist_ok=True)

    def resolve(self, stored_name: str) -> Path:
        return self._root / stored_name

    def exists(self, stored_name: str) -> bool:
        return self.resolve(stored_name).exists()

    async def save(self, chunks: AsyncIterator[bytes], stored_name: str) -> int:
        tmp_path = self._tmp / f"{stored_name}.part"
        size = 0
        try:
            async with await open_file(tmp_path, "wb") as f:
                async for chunk in chunks:
                    await f.write(chunk)
                    size += len(chunk)
            os.replace(tmp_path, self.resolve(stored_name))
        except BaseException:
            tmp_path.unlink(missing_ok=True)
            raise
        return size

    async def delete(self, stored_name: str) -> None:
        self.resolve(stored_name).unlink(missing_ok=True)
