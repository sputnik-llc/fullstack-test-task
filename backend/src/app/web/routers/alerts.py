from fastapi import APIRouter

from app.web.dependencies import AlertServiceDependency
from app.web.schemas import AlertItem

router = APIRouter(prefix="/alerts")


@router.get("", response_model=list[AlertItem])
async def list_alerts_view(service: AlertServiceDependency):
    return await service.list_alerts()
