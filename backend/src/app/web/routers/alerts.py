from fastapi import APIRouter

from app.services.alerts import list_alerts
from app.web.schemas import AlertItem

router = APIRouter(prefix="/alerts")


@router.get("", response_model=list[AlertItem])
async def list_alerts_view():
    return await list_alerts()
