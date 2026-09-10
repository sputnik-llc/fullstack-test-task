from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.db.models import Alert, StoredFile
from src.domain.enums import AlertLevel, ProcessingStatus, ScanStatus
from src.services import pipeline_service as pipeline_module
from src.services.pipeline_service import PipelineService
from src.storage.base import FileStorage

TEXT = b"a\nb\nc\n"


@pytest.fixture
def pipeline(sync_session: Session, storage: FileStorage) -> PipelineService:
    return PipelineService(session=sync_session, storage=storage)


@pytest.fixture
def make_file(sync_session: Session, storage_dir: Path, storage: FileStorage):

    def _make(
        name: str = "doc.txt",
        mime: str = "text/plain",
        body: bytes = TEXT,
        *,
        with_blob: bool = True,
    ) -> StoredFile:
        file_id = str(uuid4())
        stored_name = f"{file_id}{Path(name).suffix}"
        if with_blob:
            (storage_dir / stored_name).write_bytes(body)

        item = StoredFile(
            id=file_id,
            title="Файл",
            original_name=name,
            stored_name=stored_name,
            mime_type=mime,
            size=len(body),
            processing_status=ProcessingStatus.UPLOADED,
        )
        sync_session.add(item)
        sync_session.commit()
        return item

    return _make


def alert_count(session: Session, file_id: str) -> int:
    return session.scalar(select(func.count()).select_from(Alert).where(Alert.file_id == file_id)) or 0


def test_scan_marks_clean_file(pipeline: PipelineService, make_file, sync_session: Session):
    file_item = make_file()

    pipeline.scan(file_item.id)

    sync_session.refresh(file_item)
    assert file_item.scan_status == ScanStatus.CLEAN
    assert file_item.scan_details == "no threats found"
    assert file_item.requires_attention is False


def test_scan_marks_suspicious_file(pipeline: PipelineService, make_file, sync_session: Session):
    file_item = make_file(name="script.sh")

    pipeline.scan(file_item.id)

    sync_session.refresh(file_item)
    assert file_item.scan_status == ScanStatus.SUSPICIOUS
    assert file_item.scan_details == "suspicious extension .sh"
    assert file_item.requires_attention is True


def test_processing_status_is_committed_before_scan_runs(
    pipeline: PipelineService,
    make_file,
    monkeypatch: pytest.MonkeyPatch,
    committed_statuses: Callable[[str], tuple[str, str]],
):
    file_item = make_file()
    seen: list[tuple[str, str]] = []
    real_scan = pipeline_module.scan

    def spy(facts):
        # Отдельное соединение видит только закоммиченное.
        seen.append(committed_statuses(file_item.id))
        return real_scan(facts)

    monkeypatch.setattr(pipeline_module, "scan", spy)

    pipeline.scan(file_item.id)

    assert seen == [(ProcessingStatus.PROCESSING, ScanStatus.PENDING)]


def test_extract_metadata_for_text(pipeline: PipelineService, make_file, sync_session: Session):
    file_item = make_file()

    pipeline.extract_metadata(file_item.id)

    sync_session.refresh(file_item)
    assert file_item.processing_status == ProcessingStatus.PROCESSED
    assert file_item.metadata_json == {
        "extension": ".txt",
        "size_bytes": len(TEXT),
        "mime_type": "text/plain",
        "line_count": 3,
        "char_count": 6,
    }


def test_extract_metadata_for_pdf(pipeline: PipelineService, make_file, sync_session: Session):
    body = b"%PDF-1.4\n/Type /Page\n/Type /Page\n"
    file_item = make_file(name="doc.pdf", mime="application/pdf", body=body)

    pipeline.extract_metadata(file_item.id)

    sync_session.refresh(file_item)
    assert file_item.metadata_json["approx_page_count"] == 2


def test_extract_metadata_fails_when_blob_is_missing(pipeline: PipelineService, make_file, sync_session: Session):
    file_item = make_file(with_blob=False)

    pipeline.extract_metadata(file_item.id)

    sync_session.refresh(file_item)
    assert file_item.processing_status == ProcessingStatus.FAILED
    assert file_item.scan_details == "stored file not found during metadata extraction"
    # Скан ещё не отрабатывал - помечаем и его как неудавшийся.
    assert file_item.scan_status == ScanStatus.FAILED


def test_missing_blob_keeps_existing_scan_result(
    pipeline: PipelineService, make_file, sync_session: Session, storage_dir: Path
):
    file_item = make_file(name="script.sh")
    pipeline.scan(file_item.id)
    (storage_dir / file_item.stored_name).unlink()

    pipeline.extract_metadata(file_item.id)

    sync_session.refresh(file_item)
    assert file_item.processing_status == ProcessingStatus.FAILED
    # Результат скана уже был - затирать его на failed незачем.
    assert file_item.scan_status == ScanStatus.SUSPICIOUS


@pytest.mark.parametrize(
    ("name", "expected_level", "expected_message"),
    [
        ("doc.txt", AlertLevel.INFO, "File processed successfully"),
        ("script.sh", AlertLevel.WARNING, "File requires attention: suspicious extension .sh"),
    ],
)
def test_alert_reflects_scan_result(
    pipeline: PipelineService,
    make_file,
    sync_session: Session,
    name: str,
    expected_level: AlertLevel,
    expected_message: str,
):
    file_item = make_file(name=name)
    pipeline.scan(file_item.id)
    pipeline.extract_metadata(file_item.id)

    pipeline.create_alert(file_item.id)

    alert = sync_session.scalar(select(Alert).where(Alert.file_id == file_item.id))
    assert alert is not None
    assert alert.level == expected_level
    assert alert.message == expected_message


def test_alert_for_failed_processing_is_critical(pipeline: PipelineService, make_file, sync_session: Session):
    file_item = make_file(with_blob=False)
    pipeline.scan(file_item.id)
    pipeline.extract_metadata(file_item.id)

    pipeline.create_alert(file_item.id)

    alert = sync_session.scalar(select(Alert).where(Alert.file_id == file_item.id))
    assert alert.level == AlertLevel.CRITICAL
    assert alert.message == "File processing failed"


def test_alert_step_is_idempotent(pipeline: PipelineService, make_file, sync_session: Session):
    file_item = make_file()
    pipeline.scan(file_item.id)
    pipeline.extract_metadata(file_item.id)

    for _ in range(3):
        pipeline.create_alert(file_item.id)

    assert alert_count(sync_session, file_item.id) == 1


@pytest.mark.parametrize("step", ["scan", "extract_metadata", "create_alert"])
def test_steps_ignore_unknown_file(pipeline: PipelineService, step: str):
    # Файл могли удалить, пока задача ждала в очереди.
    getattr(pipeline, step)("does-not-exist")


def test_full_pipeline(pipeline: PipelineService, make_file, sync_session: Session):
    file_item = make_file(name="big.js", body=b"x" * 20)

    pipeline.scan(file_item.id)
    pipeline.extract_metadata(file_item.id)
    pipeline.create_alert(file_item.id)

    sync_session.refresh(file_item)
    assert file_item.processing_status == ProcessingStatus.PROCESSED
    assert file_item.scan_status == ScanStatus.SUSPICIOUS
    assert file_item.metadata_json["extension"] == ".js"
    assert alert_count(sync_session, file_item.id) == 1
