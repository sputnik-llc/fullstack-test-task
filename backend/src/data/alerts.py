from __future__ import annotations

from typing import Any

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.data.columns import ALERT_ITEM_COLUMNS
from src.dto.alerts import AlertItem
from src.entities.alert import Alert


def _row_to_alert(row: Any) -> AlertItem:
    return AlertItem(
        id=row.id,
        file_id=row.file_id,
        level=row.level,
        message=row.message,
        created_at=row.created_at,
    )


async def list_alert_items(*, session: AsyncSession) -> list[AlertItem]:
    """Список алертов (projection AlertItem), order by created_at desc."""
    result = await session.execute(
        select(*ALERT_ITEM_COLUMNS).order_by(Alert.created_at.desc())
    )
    return [_row_to_alert(row) for row in result.all()]


async def alert_exists_for_file(*, session: AsyncSession, file_id: str) -> bool:
    """Проверить наличие хотя бы одного алерта для file_id."""
    stmt = select(exists().where(Alert.file_id == file_id))
    result = await session.execute(stmt)
    return bool(result.scalar())


async def insert_alert(
    *,
    session: AsyncSession,
    file_id: str,
    level: str,
    message: str,
) -> None:
    """Добавить алерт (без commit — commit на уровне use case / worker)."""
    session.add(Alert(file_id=file_id, level=level, message=message))
