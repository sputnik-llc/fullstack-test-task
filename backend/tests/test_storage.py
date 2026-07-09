import pytest
from fastapi import HTTPException

from src.storage import save_upload_file


class FakeUploadFile:
    def __init__(self, chunks: list[bytes]):
        self._chunks = chunks

    async def read(self, size: int) -> bytes:
        if not self._chunks:
            return b""
        return self._chunks.pop(0)


async def test_save_upload_file_writes_chunks(tmp_path):
    destination = tmp_path / "stored.txt"
    upload = FakeUploadFile([b"hello ", b"world"])

    size = await save_upload_file(upload, destination, max_size=100)

    assert size == 11
    assert destination.read_bytes() == b"hello world"


async def test_save_upload_file_removes_partial_file_when_limit_exceeded(tmp_path):
    destination = tmp_path / "too-large.txt"
    upload = FakeUploadFile([b"first", b"second"])

    with pytest.raises(HTTPException) as exc:
        await save_upload_file(upload, destination, max_size=6)

    assert exc.value.status_code == 413
    assert not destination.exists()
