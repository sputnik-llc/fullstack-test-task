from app.db.models import Alert
from app.repositories.alerts import AlertRepository


class AlertService:
    def __init__(self, repository: AlertRepository) -> None:
        self.repository = repository

    async def list_alerts(self) -> list[Alert]:
        return await self.repository.list()
