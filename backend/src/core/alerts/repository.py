from typing import final

from core.alerts.models import Alert
from core.common.repository import BaseRepository


@final
class AlertsRepository(BaseRepository[Alert, int]):
    model = Alert
