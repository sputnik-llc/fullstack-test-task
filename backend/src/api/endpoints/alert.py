from fastapi import APIRouter
from fastapi import status

from api.filters.alert import AlertFilterDepends
from schemas import PaginationResponse
from schemas.alert import AlertResponse

router = APIRouter()


@router.get(
    "/",
    status_code=status.HTTP_200_OK,
    response_model=PaginationResponse[AlertResponse],
)
async def read_alerts(
    filter: AlertFilterDepends, limit: int = 20, offset: int = 0
):
    return await filter.filter(limit=limit, offset=offset)
