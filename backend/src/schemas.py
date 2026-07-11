from uuid import uuid4, UUID
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from .enums import MimeType, ProcessingStatus, ScanStatus, FileExtention, AlertLevel


class ErrResponse(BaseModel):
    detail: str


CleanTitleStr = Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)]


class FileCreateRequest(BaseModel):
    title: CleanTitleStr = Field(..., examples=["ФайлСЧитамиНаКс"])


class FileUpdateRequest(BaseModel):
    title: CleanTitleStr = Field(..., description="New file title", examples=["ОбновленныйФайлСЧитамиНаКс"])


class FileItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(..., examples=[uuid4()])
    title: str = Field(..., examples=["ФайлСЧитамиНаКс"])
    original_name: str = Field(..., description="File name", examples=["ФайлСЧитамиНаКс.exe"])
    mime_type: str = Field(..., description="content type", examples=[MimeType.octet_stream])
    size: int = Field(..., examples=[100,])
    processing_status: ProcessingStatus = Field(..., examples=[ProcessingStatus.processed])
    scan_status: str | None = Field(..., description="Status process for scanning file", examples=[ScanStatus.clean])
    scan_details: str | None = Field(..., description="Messsage result scanning file", examples=["no threats found"])
    requires_attention: bool = Field(..., examples=[True])
    metadata_json: dict | None
    created_at: datetime = Field(..., examples=[datetime.now()])
    updated_at: datetime = Field(..., examples=[datetime.now()])


class AlertItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., examples=[123])
    file_id: UUID = Field(..., examples=[uuid4()])
    level: AlertLevel = Field(..., examples=[AlertLevel.info])
    message: str = Field(..., description="Alert description", examples=["File processed successfully"])
    created_at: datetime = Field(..., examples=[datetime.now()])


class MetadataSchema(BaseModel):
    model_config = ConfigDict(exclude_none=True)

    extension: str = Field(..., description="Suffix file object", examples=[FileExtention.exe])
    size_bytes: int = Field(..., examples=[111])
    mime_type: str = Field(..., examples=[MimeType.pdf])
    line_count: int | None = Field(None, description="Count lines in file content", examples=[111])
    char_count: int | None = Field(None, description="Char count in file content", examples=[111])
    approx_page_count: int | None = Field(None, description="Pages in file content", examples=[111])
