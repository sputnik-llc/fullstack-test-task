from datetime import date
from operator import itemgetter
from typing import Annotated

from fastapi_filter import FilterDepends
from fastapi_filter.contrib.sqlalchemy import Filter
from sqlalchemy import desc
from sqlalchemy import func
from sqlalchemy import select

from constants import AlertLevel
from databases.pg import get_async_session
from models import Alert
from schemas import PaginationResponse
from schemas.alert import AlertResponse


class AlertFilter(Filter):
    level: AlertLevel | None = None
    created_at__gte: date | None = None
    created_at__lte: date | None = None
    file_ids: list[int] | None = None

    class Constants(Filter.Constants):
        model = Alert

    async def filter(
        self, limit: int = 20, offset: int = 0
    ) -> PaginationResponse[AlertResponse]:
        async for session in get_async_session():
            statement = select(
                self.Constants.model, func.count().over().label("count")
            )

            if self.level:
                statement = statement.where(
                    self.Constants.model.level == self.level
                )

            if self.created_at__gte:
                statement = statement.where(
                    func.date(
                        self.Constants.model.created_at >= self.created_at__gte
                    )
                )

            if self.created_at__lte:
                statement = statement.where(
                    func.date(
                        self.Constants.model.created_at <= self.created_at__lte
                    )
                )

            if self.file_ids:
                statement = statement.where(
                    self.Constants.model.file_id.in_(self.file_ids)
                )

            statement = (
                statement.limit(limit)
                .offset(offset)
                .order_by(desc(self.Constants.model.created_at))
            )
            result = await session.execute(statement)
            rows = result.mappings().all()

        return PaginationResponse.create(
            limit=limit,
            offset=offset,
            count=rows[0]["count"] if rows else 0,
            items=list(map(itemgetter(f"{self.model.__name__}"), rows)),
        )


AlertFilterDepends = Annotated[AlertFilter, FilterDepends(AlertFilter)]
