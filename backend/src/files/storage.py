from pathlib import Path


class FileStorage:
    def __init__(self, storage_dir: Path):
        self.storage_dir = storage_dir

    def save(self, stored_name: str, content: bytes) -> Path:
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        stored_path = self._path(stored_name)
        stored_path.write_bytes(content)

        return stored_path

    def get_path(self, stored_name: str) -> Path:
        path = self._path(stored_name)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {stored_name}")

        return path

    def _path(self, stored_name: str) -> Path:
        return self.storage_dir / stored_name
    
    def delete(self, stored_name: str) -> None:
        self._path(stored_name).unlink(missing_ok=True)
