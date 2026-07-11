"""Column projections aligned with response DTOs."""

from src.entities.alert import Alert
from src.entities.stored_file import StoredFile

FILE_ITEM_COLUMNS = (
    StoredFile.id,
    StoredFile.title,
    StoredFile.original_name,
    StoredFile.mime_type,
    StoredFile.size,
    StoredFile.processing_status,
    StoredFile.scan_status,
    StoredFile.scan_details,
    StoredFile.metadata_json,
    StoredFile.requires_attention,
    StoredFile.created_at,
    StoredFile.updated_at,
)

ALERT_ITEM_COLUMNS = (
    Alert.id,
    Alert.file_id,
    Alert.level,
    Alert.message,
    Alert.created_at,
)

STORAGE_REF_COLUMNS = (
    StoredFile.id,
    StoredFile.stored_name,
    StoredFile.original_name,
    StoredFile.mime_type,
)

PIPELINE_COLUMNS = (
    StoredFile.id,
    StoredFile.title,
    StoredFile.original_name,
    StoredFile.stored_name,
    StoredFile.mime_type,
    StoredFile.size,
    StoredFile.processing_status,
    StoredFile.scan_status,
    StoredFile.scan_details,
    StoredFile.metadata_json,
    StoredFile.requires_attention,
)
