from pathlib import Path


class LocalFileStorage:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    def path(self, key: str) -> Path:
        return self.directory / key

    def exists(self, key: str) -> bool:
        return self.path(key).exists()

    def read_file(self, filename: str) -> bytes:
        return self.path(filename).read_bytes()

    def save_file(self, filename: str, content: bytes) -> None:
        self.path(filename).write_bytes(content)

    def delete(self, key: str, *, missing_ok: bool = False) -> None:
        self.path(key).unlink(missing_ok=missing_ok)
