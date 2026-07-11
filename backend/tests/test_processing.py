from sqlalchemy import select

from src.models import Alert, StoredFile
from src.services.processing import ProcessingService


async def _make_file(session, storage, *, stored_name, content, mime, original, size=None):
    storage.path(stored_name).write_bytes(content)
    file_item = StoredFile(
        id=stored_name,
        title="t",
        original_name=original,
        stored_name=stored_name,
        mime_type=mime,
        size=size if size is not None else len(content),
        processing_status="uploaded",
        requires_attention=False,
    )
    session.add(file_item)
    await session.commit()
    return file_item


async def _alerts_for(session, file_id):
    result = await session.execute(select(Alert).where(Alert.file_id == file_id))
    return list(result.scalars().all())


async def test_clean_text_file(session, storage):
    file_item = await _make_file(
        session,
        storage,
        stored_name="a.txt",
        content=b"l1\nl2\nl3\n",
        mime="text/plain",
        original="note.txt",
    )

    await ProcessingService(session, storage).process(file_item.id)
    await session.refresh(file_item)

    assert file_item.processing_status == "processed"
    assert file_item.scan_status == "clean"
    assert file_item.scan_details == "no threats found"
    assert file_item.requires_attention is False
    assert file_item.metadata_json["line_count"] == 3
    assert file_item.metadata_json["char_count"] == 9

    alerts = await _alerts_for(session, file_item.id)
    assert len(alerts) == 1
    assert alerts[0].level == "info"
    assert alerts[0].message == "File processed successfully"


async def test_suspicious_extension(session, storage):
    file_item = await _make_file(
        session,
        storage,
        stored_name="b.exe",
        content=b"MZ",
        mime="application/octet-stream",
        original="virus.exe",
    )

    await ProcessingService(session, storage).process(file_item.id)
    await session.refresh(file_item)

    assert file_item.scan_status == "suspicious"
    assert file_item.scan_details == "suspicious extension .exe"
    assert file_item.requires_attention is True

    alerts = await _alerts_for(session, file_item.id)
    assert alerts[0].level == "warning"
    assert alerts[0].message == "File requires attention: suspicious extension .exe"


async def test_large_file_flagged(session, storage):
    file_item = await _make_file(
        session,
        storage,
        stored_name="c.bin",
        content=b"x",
        mime="application/octet-stream",
        original="big.bin",
        size=10 * 1024 * 1024 + 1,
    )

    await ProcessingService(session, storage).process(file_item.id)
    await session.refresh(file_item)

    assert file_item.scan_status == "suspicious"
    assert file_item.scan_details == "file is larger than 10 MB"


async def test_pdf_page_count(session, storage):
    content = b"%PDF-1.4\n/Type /Page\n/Type /Page\n/Type /Page\n"
    file_item = await _make_file(
        session,
        storage,
        stored_name="d.pdf",
        content=content,
        mime="application/pdf",
        original="doc.pdf",
    )

    await ProcessingService(session, storage).process(file_item.id)
    await session.refresh(file_item)

    assert file_item.scan_status == "clean"
    assert file_item.metadata_json["approx_page_count"] == 3


async def test_pdf_mime_mismatch(session, storage):
    file_item = await _make_file(
        session,
        storage,
        stored_name="e.pdf",
        content=b"x",
        mime="text/plain",
        original="fake.pdf",
    )

    await ProcessingService(session, storage).process(file_item.id)
    await session.refresh(file_item)

    assert file_item.scan_status == "suspicious"
    assert file_item.scan_details == "pdf extension does not match mime type"


async def test_missing_stored_file_fails(session, storage):
    file_item = StoredFile(
        id="gone.txt",
        title="t",
        original_name="gone.txt",
        stored_name="gone.txt",
        mime_type="text/plain",
        size=10,
        processing_status="uploaded",
        requires_attention=False,
    )
    session.add(file_item)
    await session.commit()

    await ProcessingService(session, storage).process(file_item.id)
    await session.refresh(file_item)

    assert file_item.processing_status == "failed"
    assert file_item.scan_details == "stored file not found during metadata extraction"

    alerts = await _alerts_for(session, file_item.id)
    assert alerts[0].level == "critical"
    assert alerts[0].message == "File processing failed"
