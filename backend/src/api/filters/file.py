from datetime import date
from operator import itemgetter
from typing import Annotated

from fastapi_filter import FilterDepends
from fastapi_filter.contrib.sqlalchemy import Filter
from sqlalchemy import desc
from sqlalchemy import func
from sqlalchemy import select

from constants import FileProcessingStatus
from constants import ScanStatus
from databases.pg import get_async_session
from models import StoredFile
from schemas import PaginationResponse
from schemas.file import FileResponse


class FileFilter(Filter):
    size__gte: int | None = None
    size__lte: int | None = None
    processing_status: FileProcessingStatus | None = None
    scan_status: ScanStatus | None = None
    created_at__gte: date | None = None
    created_at__lte: date | None = None
    updated_at_gte: date | None = None
    updated_at_lte: date | None = None

    class Constants(Filter.Constants):
        model = StoredFile

    async def filter(
        self, limit: int = 20, offset: int = 0
    ) -> PaginationResponse[FileResponse]:
        async for session in get_async_session():
            statement = select(
                self.Constants.model, func.count().over().label("count")
            )
            if self.size__gte:
                statement = statement.where(
                    self.Constants.model.size >= self.size__gte
                )

            if self.size__lte:
                statement = statement.where(
                    self.Constants.model.size <= self.size__lte
                )

            if self.processing_status:
                statement = statement.where(
                    self.Constants.model.processing_status
                    == self.processing_status
                )

            if self.scan_status:
                statement = statement.where(
                    self.Constants.model.scan_status == self.scan_status
                )

            if self.created_at__gte:
                statement = statement.where(
                    func.date(self.Constants.model.created_at)
                    >= self.created_at__gte
                )

            if self.created_at__lte:
                statement = statement.where(
                    func.date(self.Constants.model.created_at)
                    <= self.created_at__lte
                )

            if self.updated_at_gte:
                statement = statement.where(
                    func.date(self.Constants.model.updated_at)
                    >= self.updated_at_gte
                )

            if self.updated_at_lte:
                statement = statement.where(
                    func.date(self.Constants.model.updated_at)
                    <= self.updated_at_lte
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


FileFilterDepends = Annotated[FileFilter, FilterDepends(FileFilter)]
