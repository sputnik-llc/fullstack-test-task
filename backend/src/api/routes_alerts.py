from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import db_session
from src.dto.alerts import AlertItem
from src.use_cases import files as files_uc

router = APIRouter(tags=["alerts"])


@router.get("/alerts", response_model=list[AlertItem])
async def list_alerts_view(session: AsyncSession = Depends(db_session)) -> list[AlertItem]:
    return await files_uc.list_alerts(session=session)
