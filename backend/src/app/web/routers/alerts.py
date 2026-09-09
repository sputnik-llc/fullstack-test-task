from fastapi import APIRouter, Query

from app.domain.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.web.dependencies import AlertServiceDependency
from app.web.pagination import decode_alert_cursor, encode_alert_cursor
from app.web.schemas import AlertPageResponse

router = APIRouter(prefix="/alerts")


@router.get("", response_model=AlertPageResponse)
async def list_alerts_view(
    service: AlertServiceDependency,
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    cursor: str | None = Query(default=None, max_length=512),
):
    page = await service.list_alerts(limit=limit, cursor=decode_alert_cursor(cursor))
    return {"items": page.items, "next_cursor": encode_alert_cursor(page.next_cursor)}
