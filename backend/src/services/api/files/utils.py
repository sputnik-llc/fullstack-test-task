import shutil
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from fastapi import UploadFile


def stream_to_disk(upload_file: UploadFile, destination: Path) -> int:
    """Copy the upload to disk in chunks and return the bytes written.

    Meant to run in a worker thread via `run_in_threadpool`.
    `shutil.copyfileobj` streams in fixed-size chunks, so the event loop is
    never blocked and the whole file is never held in memory.
    """
    upload_file.file.seek(0)
    with destination.open("wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)
    return destination.stat().st_size
