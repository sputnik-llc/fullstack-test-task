from uuid import UUID
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, func, sql
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from .enums import ProcessingStatus, AlertLevel, ScanStatus


class Base(DeclarativeBase):
    pass


class StoredFile(Base):
    __tablename__ = "files"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    original_name: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(255), unique=True)
    mime_type: Mapped[str] = mapped_column(String(255))
    size: Mapped[int]
    processing_status: Mapped[ProcessingStatus] = mapped_column(default=ProcessingStatus.uploaded)
    scan_status: Mapped[ScanStatus | None]
    scan_details: Mapped[str | None] = mapped_column(String(500))
    metadata_json: Mapped[dict | None] = mapped_column(JSON)
    requires_attention: Mapped[bool] = mapped_column(server_default=sql.true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        server_onupdate=func.now(),
    )


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    file_id: Mapped[UUID] = mapped_column(ForeignKey("files.id", ondelete="CASCADE"))
    level: Mapped[AlertLevel]
    message: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
