from typing import final, override

from core.alerts.repository import AlertsRepository
from services.api.alerts.schemas import AlertItem
from services.api.common.services import BaseService


@final
class ListAlertsService(BaseService):
    @override
    async def execute(self, limit: int, offset: int) -> list[AlertItem]:
        repository = AlertsRepository(session=self.session)
        alerts = await repository.list(limit=limit, offset=offset)
        return [AlertItem.model_validate(alert) for alert in alerts]
