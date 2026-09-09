from app.domain.pagination import MAX_PAGE_SIZE, AlertCursor, AlertPage
from app.repositories.alerts import AlertRepository


class AlertService:
    def __init__(self, repository: AlertRepository) -> None:
        self.repository = repository

    async def list_alerts(self, *, limit: int, cursor: AlertCursor | None = None) -> AlertPage:
        if not 1 <= limit <= MAX_PAGE_SIZE:
            raise ValueError(f"Alert page size must be between 1 and {MAX_PAGE_SIZE}")
        alerts = await self.repository.list(limit=limit + 1, cursor=cursor)
        items = alerts[:limit]
        next_cursor = None
        if len(alerts) > limit:
            last = items[-1]
            next_cursor = AlertCursor(created_at=last.created_at, id=last.id)
        return AlertPage(items=items, next_cursor=next_cursor)
