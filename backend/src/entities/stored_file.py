from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, JSON, String, func
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base


class StoredFile(Base):
    """Таблица files: загруженные файлы и статусы обработки."""

    __tablename__ = "files"
    __table_args__ = {"comment": "Загруженные файлы и результаты фоновой обработки"}

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        comment="UUID файла",
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Отображаемое название",
    )
    original_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Исходное имя загруженного файла",
    )
    stored_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        comment="Имя объекта в файловом хранилище (внутреннее)",
    )
    mime_type: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="MIME-тип",
    )
    size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Размер в байтах",
    )
    processing_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="uploaded",
        comment="uploaded | processing | processed | failed",
    )
    scan_status: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="clean | suspicious | failed",
    )
    scan_details: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        comment="Детали проверки",
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        comment="Извлечённые метаданные",
    )
    requires_attention: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Флаг необходимости внимания",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="Время создания",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="Время обновления",
    )
