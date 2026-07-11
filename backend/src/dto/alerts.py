from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AlertItem(BaseModel):
    """Алерт по результатам обработки файла."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="Идентификатор алерта", examples=[1])
    file_id: str = Field(
        ...,
        description="UUID связанного файла",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    level: str = Field(
        ...,
        description="Уровень: info | warning | critical",
        examples=["info"],
    )
    message: str = Field(
        ...,
        description="Текст сообщения",
        examples=["File processed successfully"],
    )
    created_at: datetime = Field(..., description="Время создания алерта (UTC)")
