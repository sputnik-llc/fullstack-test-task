from datetime import datetime

from pydantic import BaseModel, ConfigDict, computed_field

from app.domain.alerts import AlertLevel
from app.domain.processing import ProcessingStatus
from app.domain.scan import ScanStatus


class FileItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    original_name: str
    mime_type: str
    size: int
    processing_status: ProcessingStatus
    scan_status: ScanStatus | None
    scan_details: list[str] | None
    metadata_json: dict | None
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def requires_attention(self) -> bool:
        return self.scan_status == ScanStatus.SUSPICIOUS


class FilePageResponse(BaseModel):
    items: list[FileItem]
    next_cursor: str | None


class FileUpdate(BaseModel):
    title: str


class AlertItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    file_id: str
    level: AlertLevel
    message: str
    created_at: datetime


class AlertPageResponse(BaseModel):
    items: list[AlertItem]
    next_cursor: str | None
