"""Use-case level tests for create/update/delete with injectable enqueue."""

from __future__ import annotations

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.datastructures import Headers

from src.data import files as files_data
from src.errors import ResourceNotFoundError, ValidationDomainError
from src.use_cases import files as files_uc


def _upload(filename: str, content: bytes, content_type: str = "text/plain") -> UploadFile:
    upload = UploadFile(
        filename=filename,
        file=AsyncMock(),
        headers=Headers({"content-type": content_type}),
    )
    upload.read = AsyncMock(side_effect=[content, b""])
    return upload


@pytest.mark.asyncio
async def test_create_file_success_and_enqueue(
    settings, db_session_factory: async_sessionmaker[AsyncSession], clean_db
) -> None:
    calls: list[str] = []

    async with db_session_factory() as session:
        item = await files_uc.create_file(
            session=session,
            title="  hello  ",
            upload_file=_upload("a.txt", b"data"),
            enqueue=lambda **kw: calls.append(kw["file_id"]),
        )
        assert item.title == "hello"
        assert item.processing_status == "uploaded"
        assert item.id in calls
        assert "stored_name" not in item.model_dump()


@pytest.mark.asyncio
async def test_create_file_enqueue_error_keeps_row(
    settings, db_session_factory: async_sessionmaker[AsyncSession], clean_db
) -> None:
    def boom(*, file_id: str) -> None:
        raise RuntimeError("redis down")

    async with db_session_factory() as session:
        item = await files_uc.create_file(
            session=session,
            title="kept",
            upload_file=_upload("a.txt", b"data"),
            enqueue=boom,
        )
        loaded = await files_data.get_file_item(session=session, file_id=item.id)
        assert loaded is not None
        assert loaded.processing_status == "uploaded"


@pytest.mark.asyncio
async def test_update_delete_not_found(
    settings, db_session_factory: async_sessionmaker[AsyncSession], clean_db
) -> None:
    missing = str(uuid4())
    async with db_session_factory() as session:
        with pytest.raises(ResourceNotFoundError):
            await files_uc.get_file(session=session, file_id=missing)
        with pytest.raises(ResourceNotFoundError):
            await files_uc.update_file(session=session, file_id=missing, title="x")
        with pytest.raises(ResourceNotFoundError):
            await files_uc.delete_file(session=session, file_id=missing)
        with pytest.raises(ValidationDomainError):
            await files_uc.update_file(session=session, file_id=missing, title="  ")
