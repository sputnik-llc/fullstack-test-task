from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_session
from services.api.alerts.schemas import AlertItem
from services.api.alerts.services.list_alerts import ListAlertsService

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertItem])
async def get_list_view(
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> list[AlertItem]:
    service = ListAlertsService(session=session)
    return await service.execute(limit=limit, offset=offset)
