from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import db_session
from src.dto.alerts import AlertItem
from src.use_cases import files as files_uc

router = APIRouter(tags=["alerts"])


@router.get(
    "/alerts",
    response_model=list[AlertItem],
    summary="Список алертов",
    description="Возвращает алерты, отсортированные по дате создания (новые первыми).",
    responses={200: {"description": "Список алертов"}},
)
async def list_alerts_view(session: AsyncSession = Depends(db_session)) -> list[AlertItem]:
    """Получить ленту алертов по обработке файлов."""
    return await files_uc.list_alerts(session=session)
