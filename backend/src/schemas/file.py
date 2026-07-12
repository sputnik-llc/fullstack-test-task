from datetime import datetime

from pydantic import BaseModel

from constants import FileProcessingStatus
from constants import ScanStatus


class FileBase(BaseModel):
    title: str
    original_name: str
    mime_type: str
    size: int
    processing_status: FileProcessingStatus
    scan_status: ScanStatus | None
    scan_details: str | None
    metadata_json: dict | None
    requires_attention: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None


class FileCreate(FileBase):
    stored_name: str


class FileResponse(FileBase):
    id: int
