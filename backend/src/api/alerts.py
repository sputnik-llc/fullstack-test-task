from fastapi import APIRouter

from src.api.deps import AlertServiceDep
from src.api.schemas import AlertItem

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertItem])
async def list_alerts(alerts: AlertServiceDep):
    return await alerts.list()
