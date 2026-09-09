from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.db.models import StoredFile

DEFAULT_FILE_PAGE_SIZE = 20
MAX_FILE_PAGE_SIZE = 100


@dataclass(frozen=True)
class FileCursor:
    created_at: datetime
    id: str


@dataclass
class FilePage:
    items: list[StoredFile]
    next_cursor: FileCursor | None
