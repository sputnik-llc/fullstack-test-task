from datetime import datetime

from pydantic import BaseModel


class AlertBase(BaseModel):
    file_id: str
    level: str
    message: str
    created_at: datetime


class AlertResponse(AlertBase):
    id: int
