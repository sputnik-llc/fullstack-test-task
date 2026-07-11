from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FileItem(BaseModel):
    """Публичное представление файла в API (без внутреннего stored_name)."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(
        ...,
        description="UUID файла",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    title: str = Field(
        ...,
        description="Отображаемое название файла",
        min_length=1,
        max_length=255,
        examples=["Договор с подрядчиком"],
    )
    original_name: str = Field(
        ...,
        description="Исходное имя загруженного файла",
        examples=["contract.pdf"],
    )
    mime_type: str = Field(
        ...,
        description="MIME-тип содержимого",
        examples=["application/pdf"],
    )
    size: int = Field(
        ...,
        description="Размер файла в байтах",
        ge=0,
        examples=[1024],
    )
    processing_status: str = Field(
        ...,
        description="Статус обработки: uploaded | processing | processed | failed",
        examples=["processed"],
    )
    scan_status: str | None = Field(
        None,
        description="Результат проверки: clean | suspicious | failed | null до обработки",
        examples=["clean"],
    )
    scan_details: str | None = Field(
        None,
        description="Текстовое описание результата проверки",
        examples=["no threats found"],
    )
    metadata_json: dict[str, Any] | None = Field(
        None,
        description="Извлечённые метаданные (extension, size_bytes, mime_type и доп. поля)",
        examples=[{"extension": ".pdf", "size_bytes": 1024, "mime_type": "application/pdf"}],
    )
    requires_attention: bool = Field(
        ...,
        description="Требует внимания (подозрительный или ошибочный файл)",
        examples=[False],
    )
    created_at: datetime = Field(..., description="Время создания записи (UTC)")
    updated_at: datetime = Field(..., description="Время последнего обновления (UTC)")


class FileUpdate(BaseModel):
    """Тело запроса на обновление метаданных файла."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Новое название файла",
        examples=["Обновлённый договор"],
    )

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title must not be empty")
        return cleaned
