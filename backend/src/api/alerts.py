from typing import Annotated

from fastapi import APIRouter, Depends

from src.alerts.repository import AlertRepository
from src.api.deps import get_alert_repository
from src.schemas import AlertItem

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertItem])
async def list_alerts_view(
    repository: Annotated[AlertRepository, Depends(get_alert_repository)],
):
    return await repository.list_ordered()
