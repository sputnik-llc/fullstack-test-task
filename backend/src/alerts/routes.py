from fastapi import APIRouter

from src.alerts.schemas import AlertItem
from src.alerts.service import list_alerts

alerts_router = APIRouter(prefix="/alerts", tags=["alerts"])


@alerts_router.get("/", response_model=list[AlertItem])
async def list_alerts_view():
    return await list_alerts()
