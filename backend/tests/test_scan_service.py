from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select

from src.core.config import Settings
from src.db.models import Alert, StoredFile
from src.services.scan_service import process_file


async def _seed(
    session,
    storage,
    *,
    stored_name: str,
    original_name: str,
    mime_type: str,
    content: bytes | None = None,
    size: int | None = None,
) -> StoredFile:
    if content is not None:
        storage.path_for(stored_name).write_bytes(content)
        size = len(content)
    file = StoredFile(
        id=str(uuid4()),
        title="t",
        original_name=original_name,
        stored_name=stored_name,
        mime_type=mime_type,
        size=size or 0,
        processing_status="uploaded",
    )
    session.add(file)
    await session.commit()
    return file


async def _alerts(session) -> list[Alert]:
    return list((await session.execute(select(Alert))).scalars().all())


async def test_clean_text_file(session, storage) -> None:
    settings = Settings()
    file = await _seed(
        session,
        storage,
        stored_name="a.txt",
        original_name="a.txt",
        mime_type="text/plain",
        content=b"hello\nworld",
    )

    await process_file(session, storage, file.id, settings)
    await session.refresh(file)

    assert file.processing_status == "processed"
    assert file.scan_status == "clean"
    assert file.requires_attention is False
    assert file.metadata_json is not None
    assert file.metadata_json["line_count"] == 2

    alerts = await _alerts(session)
    assert len(alerts) == 1
    assert alerts[0].level == "info"


async def test_suspicious_exe(session, storage) -> None:
    settings = Settings()
    file = await _seed(
        session,
        storage,
        stored_name="x.exe",
        original_name="x.exe",
        mime_type="application/octet-stream",
        content=b"MZ",
    )

    await process_file(session, storage, file.id, settings)
    await session.refresh(file)

    assert file.scan_status == "suspicious"
    assert file.requires_attention is True

    alerts = await _alerts(session)
    assert alerts[0].level == "warning"


async def test_missing_file_marks_failed(session, storage) -> None:
    settings = Settings()
    # Row exists, but nothing was written to storage.
    file = await _seed(
        session,
        storage,
        stored_name="ghost.bin",
        original_name="ghost.bin",
        mime_type="application/octet-stream",
        size=10,
    )

    await process_file(session, storage, file.id, settings)
    await session.refresh(file)

    assert file.processing_status == "failed"
    alerts = await _alerts(session)
    assert alerts[0].level == "critical"


async def test_unknown_file_id_is_noop(session, storage) -> None:
    await process_file(session, storage, "does-not-exist", Settings())
    assert await _alerts(session) == []
