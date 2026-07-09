from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from src.config import get_settings


CHUNK_SIZE = 1024 * 1024
STORAGE_DIR = get_settings().storage_dir
STORAGE_DIR.mkdir(parents=True, exist_ok=True)


async def save_upload_file(upload_file: UploadFile, destination: Path, max_size: int) -> int:
    size = 0
    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        with destination.open("wb") as output:
            while chunk := await upload_file.read(CHUNK_SIZE):
                size += len(chunk)
                if size > max_size:
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail="File is too large",
                    )
                output.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    return size
