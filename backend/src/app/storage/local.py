from pathlib import Path


class LocalFileStorage:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    def path(self, key: str) -> Path:
        return self.directory / key

    def exists(self, key: str) -> bool:
        return self.path(key).exists()

    def read_text(self, key: str) -> str:
        return self.path(key).read_text(encoding="utf-8", errors="ignore")

    def read_bytes(self, key: str) -> bytes:
        return self.path(key).read_bytes()
