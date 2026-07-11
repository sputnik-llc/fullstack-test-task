from src.data.columns import ALERT_ITEM_COLUMNS, FILE_ITEM_COLUMNS, PIPELINE_COLUMNS, STORAGE_REF_COLUMNS
from src.dto.alerts import AlertItem
from src.dto.files import FileItem
from src.entities.stored_file import StoredFile


def test_file_item_projection_excludes_stored_name():
    names = {col.key for col in FILE_ITEM_COLUMNS}
    assert "stored_name" not in names
    schema_fields = set(FileItem.model_fields.keys())
    assert names == schema_fields
    assert "stored_name" in StoredFile.__table__.c


def test_alert_item_projection_matches_dto():
    names = {col.key for col in ALERT_ITEM_COLUMNS}
    assert names == set(AlertItem.model_fields.keys())


def test_storage_ref_includes_stored_name():
    names = {col.key for col in STORAGE_REF_COLUMNS}
    assert "stored_name" in names
    assert "id" in names


def test_pipeline_columns_include_worker_fields():
    names = {col.key for col in PIPELINE_COLUMNS}
    assert {"stored_name", "processing_status", "scan_status", "metadata_json"} <= names
