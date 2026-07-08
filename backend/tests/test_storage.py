from __future__ import annotations

import pytest

from src.core.exceptions import EmptyFileError, FileTooLargeError
from tests.conftest import make_upload


async def test_save_upload_persists_and_reports_size(storage) -> None:
    data = b"x" * (1024 * 3 + 17)
    name, size = await storage.save_upload(make_upload(data, "big.bin"), max_bytes=10 * 1024 * 1024)
    assert size == len(data)
    assert storage.path_for(name).read_bytes() == data


async def test_save_upload_rejects_oversize(storage) -> None:
    with pytest.raises(FileTooLargeError):
        await storage.save_upload(make_upload(b"x" * 100, "big.bin"), max_bytes=10)
    # Partial file must be cleaned up.
    assert not any(storage.base_dir.iterdir())


async def test_save_upload_rejects_empty(storage) -> None:
    with pytest.raises(EmptyFileError):
        await storage.save_upload(make_upload(b"", "empty.bin"), max_bytes=1000)
    assert not any(storage.base_dir.iterdir())
