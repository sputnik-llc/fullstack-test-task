from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.db.session import get_session
from src.storage.local_storage import LocalStorage

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@lru_cache(maxsize=1)
def _storage() -> LocalStorage:
    return LocalStorage(get_settings().storage_dir)


def get_storage() -> LocalStorage:
    return _storage()


def get_max_upload_bytes() -> int:
    return get_settings().max_upload_bytes


def get_scan_enqueue() -> Callable[[str], None]:
    from src.tasks.tasks import process_uploaded_file

    def enqueue(file_id: str) -> None:
        process_uploaded_file.delay(file_id)

    return enqueue


StorageDep = Annotated[LocalStorage, Depends(get_storage)]
MaxUploadBytes = Annotated[int, Depends(get_max_upload_bytes)]
ScanEnqueueDep = Annotated[Callable[[str], None], Depends(get_scan_enqueue)]
