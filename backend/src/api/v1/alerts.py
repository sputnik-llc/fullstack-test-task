from __future__ import annotations

from fastapi import APIRouter

from src.api.deps import SessionDep
from src.db.models import Alert
from src.schemas.alerts import AlertItem
from src.services import alert_service

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertItem])
async def list_alerts(session: SessionDep) -> list[Alert]:
    return await alert_service.list_alerts(session)
