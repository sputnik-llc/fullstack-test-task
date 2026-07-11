from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(tags=["system"])


class HealthResponse(BaseModel):
    """Ответ health-check."""

    status: str = Field(..., description="Статус сервиса", examples=["ok"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Проверка доступности API",
    description="Лёгкий health-check без обращения к БД.",
    responses={200: {"description": "Сервис доступен"}},
)
async def health() -> HealthResponse:
    """Вернуть статус API."""
    return HealthResponse(status="ok")
