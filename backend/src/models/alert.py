from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from constants import AlertLevel
from databases.pg import Base


class Alert(Base):
    """
    Модель аллетров

    ## Attrs:

        - id: int - идентифкатор
        - level: AlertLevel - уровень алерта
        - message: str - сообщение
        - created_at: datetime - дата и время создания
        - file_id: int - идентификатор файла FK files
    """

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True, unique=True, index=True
    )
    level: Mapped[ENUM] = mapped_column(ENUM(AlertLevel, create_type=False))
    message: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    file_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("files.id", ondelete="CASCADE"), index=True
    )
