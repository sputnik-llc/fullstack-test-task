from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base


class Alert(Base):
    """Таблица alerts: уведомления по результатам обработки файлов."""

    __tablename__ = "alerts"
    __table_args__ = {"comment": "Алерты по файлам (info/warning/critical)"}

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Идентификатор алерта",
    )
    file_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Ссылка на files.id",
    )
    level: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="info | warning | critical",
    )
    message: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Текст алерта",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="Время создания",
    )
