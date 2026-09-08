from datetime import datetime

from pydantic import BaseModel, ConfigDict, computed_field


class FileItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    original_name: str
    mime_type: str
    size: int
    processing_status: str
    scan_status: str | None
    scan_details: list[str] | None
    metadata_json: dict | None
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def requires_attention(self) -> bool:
        return self.scan_status == "suspicious"


class FileUpdate(BaseModel):
    title: str


class AlertItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    file_id: str
    level: str
    message: str
    created_at: datetime
