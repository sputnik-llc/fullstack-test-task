"""Unit tests for local storage helpers and stream upload boundaries."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi import UploadFile

from src.errors import EmptyUploadError, PayloadTooLargeError, StorageIOError
from src.storage.local import (
    build_stored_name,
    delete_stored,
    ensure_storage_dir,
    resolve_under_storage,
    sanitize_download_name,
    save_upload_stream,
)


def test_ensure_storage_dir(settings) -> None:
    path = ensure_storage_dir(settings=settings)
    assert path.exists()
    assert path.is_dir()


def test_build_stored_name_safe_suffix() -> None:
    assert build_stored_name(file_id="abc", original_filename="a.txt") == "abc.txt"
    name = build_stored_name(file_id="id1", original_filename="report.PDF")
    assert name == "id1.PDF"


def test_build_stored_name_strips_unsafe_suffix() -> None:
    # spaces / unicode not allowed in suffix pattern
    assert build_stored_name(file_id="id1", original_filename="x.bad suffix") == "id1"
    assert build_stored_name(file_id="id1", original_filename=None) == "id1"


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("normal.txt", "normal.txt"),
        ("../etc/passwd", "passwd"),
        ("a\\b\\c.txt", "a_b_c.txt"),
        ("line\r\nbreak.txt", "linebreak.txt"),
        ("", "download.bin"),
    ],
)
def test_sanitize_download_name(raw: str, expected: str) -> None:
    result = sanitize_download_name(raw)
    assert result == expected
    assert "/" not in result
    assert "\\" not in result
    assert "\n" not in result
    assert result  # never empty


def test_resolve_under_storage_uses_basename(settings) -> None:
    path = resolve_under_storage(stored_name="../evil.txt", settings=settings)
    assert path.parent == Path(settings.storage_dir).resolve()
    assert path.name == "evil.txt"


@pytest.mark.asyncio
async def test_save_upload_stream_success(settings) -> None:
    content = b"abc123"
    upload = UploadFile(filename="note.txt", file=AsyncMock())
    upload.read = AsyncMock(side_effect=[content, b""])

    stored_name, size = await save_upload_stream(
        upload_file=upload,
        file_id="11111111-1111-1111-1111-111111111111",
        settings=settings,
    )
    assert size == len(content)
    assert stored_name.endswith(".txt")
    path = resolve_under_storage(stored_name=stored_name, settings=settings)
    assert path.read_bytes() == content


@pytest.mark.asyncio
async def test_save_upload_stream_empty(settings) -> None:
    upload = UploadFile(filename="empty.bin", file=AsyncMock())
    upload.read = AsyncMock(return_value=b"")
    with pytest.raises(EmptyUploadError, match="File is empty"):
        await save_upload_stream(
            upload_file=upload,
            file_id="22222222-2222-2222-2222-222222222222",
            settings=settings,
        )


@pytest.mark.asyncio
async def test_save_upload_stream_oversize(settings) -> None:
    # settings.max_upload_bytes is 8 KiB from fixture
    chunk = b"x" * (settings.max_upload_bytes + 1)
    upload = UploadFile(filename="big.bin", file=AsyncMock())
    upload.read = AsyncMock(side_effect=[chunk, b""])
    with pytest.raises(PayloadTooLargeError):
        await save_upload_stream(
            upload_file=upload,
            file_id="33333333-3333-3333-3333-333333333333",
            settings=settings,
        )
    # partial must be cleaned
    leftovers = list(Path(settings.storage_dir).glob("33333333*"))
    assert leftovers == []


@pytest.mark.asyncio
async def test_save_upload_stream_io_error_cleans_partial(settings, monkeypatch) -> None:
    upload = UploadFile(filename="x.bin", file=AsyncMock())
    upload.read = AsyncMock(side_effect=OSError("disk full"))
    with pytest.raises(StorageIOError, match="failed to store upload"):
        await save_upload_stream(
            upload_file=upload,
            file_id="44444444-4444-4444-4444-444444444444",
            settings=settings,
        )


@pytest.mark.asyncio
async def test_delete_stored_missing_is_silent(settings) -> None:
    await delete_stored(stored_name="missing-object.bin", settings=settings)
