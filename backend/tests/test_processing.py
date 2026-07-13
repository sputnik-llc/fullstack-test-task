from uuid import uuid4

from sqlalchemy import select

from src.alerts.repository import AlertRepository
from src.files.repository import FileRepository
from src.models import Alert, StoredFile
from src.processing.service import ProcessingService


async def test_processing_is_idempotent(session, storage, tmp_path):
    stored_name = "report.txt"
    (tmp_path / stored_name).write_text("first line\nsecond line")

    file_item = StoredFile(
        id=str(uuid4()),
        title="Report",
        original_name="report.txt",
        stored_name=stored_name,
        mime_type="text/plain",
        size=22,
        processing_status="uploaded",
    )
    session.add(file_item)
    await session.commit()

    service = ProcessingService(
        session=session,
        file_repository=FileRepository(session),
        alert_repository=AlertRepository(session),
        storage=storage,
    )

    await service.process(file_item.id)
    await service.process(file_item.id)

    await session.refresh(file_item)
    alerts = await session.execute(
        select(Alert).where(Alert.file_id == file_item.id)
    )

    assert file_item.processing_status == "processed"
    assert file_item.scan_status == "clean"
    assert file_item.metadata_json["line_count"] == 2
    assert len(list(alerts.scalars())) == 1


async def test_processing_marks_missing_file_as_failed(session, storage):
    file_item = StoredFile(
        id=str(uuid4()),
        title="Missing",
        original_name="missing.txt",
        stored_name="missing.txt",
        mime_type="text/plain",
        size=1,
        processing_status="uploaded",
    )
    session.add(file_item)
    await session.commit()

    service = ProcessingService(
        session=session,
        file_repository=FileRepository(session),
        alert_repository=AlertRepository(session),
        storage=storage,
    )

    await service.process(file_item.id)

    await session.refresh(file_item)
    alerts = await session.execute(
        select(Alert).where(Alert.file_id == file_item.id)
    )

    assert file_item.processing_status == "failed"
    assert len(list(alerts.scalars())) == 1