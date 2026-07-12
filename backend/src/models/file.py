from datetime import datetime

from sqlalchemy import Boolean
from sqlalchemy import DateTime
from sqlalchemy import String
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from constants import FileProcessingStatus
from constants import ScanStatus
from databases.pg import Base


class StoredFile(Base):
    """
    Модель файла

    ## Attrs:

        - id: int - идентификатор
        - title: str - название
        - original_name: str  - Оригинальное имя
        - stored_name: str - адрес в харнилище
        - mime_type:: str - расширение
        - size: int - размер
        - processing_status: FileProcessingStatus -
          статус обработки
        - scan_status: ScanStatus - статус сканирования
        - metadata_json: dict - метаданные
        - requires_attention: bool
        - created_at: datetime - дата и время создания
        - updated_at: datetme - дата и время обновления
    """

    __tablename__ = "files"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255))
    original_name: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(255), unique=True)
    mime_type: Mapped[str] = mapped_column(String(255))
    size: Mapped[int]
    processing_status: Mapped[ENUM] = mapped_column(
        ENUM(FileProcessingStatus, create_type=False),
        default=FileProcessingStatus.UPLOADED,
    )
    scan_status: Mapped[ENUM] = mapped_column(
        ENUM(ScanStatus, create_type=False), nullable=True
    )
    scan_details: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    requires_attention: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )
