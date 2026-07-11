"""Pipeline use-case tests: clean/suspicious/failed/idempotent paths."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.data import alerts as alerts_data
from src.data import files as files_data
from src.settings import Settings
from src.storage.local import resolve_under_storage
from src.use_cases.pipeline import _extract_metadata, run_file_pipeline


async def _insert_uploaded(
    session: AsyncSession,
    *,
    settings: Settings,
    original_name: str,
    mime_type: str,
    content: bytes,
    title: str = "t",
) -> str:
    file_id = str(uuid4())
    stored_name = f"{file_id}{Path(original_name).suffix}"
    path = resolve_under_storage(stored_name=stored_name, settings=settings)
    path.write_bytes(content)
    await files_data.insert_file(
        session=session,
        file_id=file_id,
        title=title,
        original_name=original_name,
        stored_name=stored_name,
        mime_type=mime_type,
        size=len(content),
    )
    await session.commit()
    return file_id


@pytest.mark.asyncio
async def test_pipeline_clean_text(
    settings, db_session_factory: async_sessionmaker[AsyncSession], clean_db
) -> None:
    async with db_session_factory() as session:
        file_id = await _insert_uploaded(
            session,
            settings=settings,
            original_name="note.txt",
            mime_type="text/plain",
            content=b"line1\nline2\n",
        )
        await run_file_pipeline(session=session, file_id=file_id)

    async with db_session_factory() as session:
        item = await files_data.get_file_item(session=session, file_id=file_id)
        assert item is not None
        assert item.processing_status == "processed"
        assert item.scan_status == "clean"
        assert item.requires_attention is False
        assert item.metadata_json is not None
        assert item.metadata_json["line_count"] == 2
        assert item.metadata_json["char_count"] == 12
        assert await alerts_data.alert_exists_for_file(session=session, file_id=file_id)
        alerts = await alerts_data.list_alert_items(session=session)
        assert alerts[0].level == "info"
        assert alerts[0].message == "File processed successfully"


@pytest.mark.asyncio
async def test_pipeline_suspicious_js_warning_alert(
    settings, db_session_factory: async_sessionmaker[AsyncSession], clean_db
) -> None:
    async with db_session_factory() as session:
        file_id = await _insert_uploaded(
            session,
            settings=settings,
            original_name="payload.js",
            mime_type="application/javascript",
            content=b"alert(1)",
        )
        await run_file_pipeline(session=session, file_id=file_id)

    async with db_session_factory() as session:
        item = await files_data.get_file_item(session=session, file_id=file_id)
        assert item is not None
        assert item.processing_status == "processed"
        assert item.scan_status == "suspicious"
        assert item.requires_attention is True
        alerts = await alerts_data.list_alert_items(session=session)
        assert alerts[0].level == "warning"
        assert "requires attention" in alerts[0].message


@pytest.mark.asyncio
async def test_pipeline_missing_disk_failed_critical(
    settings, db_session_factory: async_sessionmaker[AsyncSession], clean_db
) -> None:
    file_id = str(uuid4())
    stored_name = f"{file_id}.bin"
    async with db_session_factory() as session:
        await files_data.insert_file(
            session=session,
            file_id=file_id,
            title="ghost",
            original_name="ghost.bin",
            stored_name=stored_name,
            mime_type="application/octet-stream",
            size=10,
        )
        await session.commit()
        # no file on disk
        await run_file_pipeline(session=session, file_id=file_id)

    async with db_session_factory() as session:
        item = await files_data.get_file_item(session=session, file_id=file_id)
        assert item is not None
        assert item.processing_status == "failed"
        assert "stored file not found" in (item.scan_details or "")
        alerts = await alerts_data.list_alert_items(session=session)
        assert alerts[0].level == "critical"


@pytest.mark.asyncio
async def test_pipeline_idempotent_noop(
    settings, db_session_factory: async_sessionmaker[AsyncSession], clean_db
) -> None:
    async with db_session_factory() as session:
        file_id = await _insert_uploaded(
            session,
            settings=settings,
            original_name="note.txt",
            mime_type="text/plain",
            content=b"x",
        )
        await run_file_pipeline(session=session, file_id=file_id)
        await run_file_pipeline(session=session, file_id=file_id)

    async with db_session_factory() as session:
        alerts = await alerts_data.list_alert_items(session=session)
        assert len([a for a in alerts if a.file_id == file_id]) == 1


@pytest.mark.asyncio
async def test_pipeline_skip_missing_row(
    settings, db_session_factory: async_sessionmaker[AsyncSession], clean_db
) -> None:
    async with db_session_factory() as session:
        await run_file_pipeline(session=session, file_id=str(uuid4()))


def test_extract_metadata_pdf(settings, tmp_path: Path) -> None:
    path = tmp_path / "a.pdf"
    path.write_bytes(b"%PDF-1.4 /Type /Page /Type /Page")
    meta = _extract_metadata(
        path=path,
        original_name="a.pdf",
        mime_type="application/pdf",
        size=path.stat().st_size,
        settings=settings,
    )
    assert meta["approx_page_count"] >= 1
    assert meta["extension"] == ".pdf"


def test_extract_metadata_binary_only_base(settings, tmp_path: Path) -> None:
    path = tmp_path / "a.bin"
    path.write_bytes(b"\x00\x01")
    meta = _extract_metadata(
        path=path,
        original_name="a.bin",
        mime_type="application/octet-stream",
        size=2,
        settings=settings,
    )
    assert set(meta.keys()) == {"extension", "size_bytes", "mime_type"}
