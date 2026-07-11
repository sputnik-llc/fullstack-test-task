from collections.abc import Sequence
from typing import Self, TypeVar
from uuid import UUID
from pathlib import Path

from fastapi import Depends
from sqlalchemy import ColumnElement, Select, UnaryExpression, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Base, StoredFile, Alert
from src.storage import dependency_session
from src.config import get_settings, Settings


T = TypeVar("T", bound=Base)


class SqlBaseRepository:

    def __init__(self, model: type[T], session: AsyncSession):
        self._model = model
        self._session = session

    async def get_by_id(self, id: int | UUID) -> T | None:
        return await self._session.get(self._model, id)  # type: ignore[arg-type]

    async def get_all(self) -> Sequence[T]:
        result = await self._session.scalars(select(self._model))
        return result.all()  # type: ignore[return-value]

    async def add(self, obj: T) -> None:
        self._session.add(obj)
        await self._session.flush()
        await self._session.refresh(obj)

    async def remove(self, obj: T) -> None:
        await self._session.delete(obj)

    @staticmethod
    def _build_query(
        query: Select,
        conditions: Sequence[ColumnElement] | None,
        order_by: Sequence[UnaryExpression] | None,
        limit: int | None,
        offset: int | None,
    ) -> Select:
        build_query = query

        if conditions:
            build_query = build_query.where(*conditions)  # type: ignore[arg-type]
        if order_by:
            build_query = build_query.order_by(*order_by)  # type: ignore[arg-type]
        if offset is not None:
            build_query = build_query.offset(offset)
        if limit is not None:
            build_query = build_query.limit(limit)

        return build_query

    async def _get_by_args(
        self,
        conditions: Sequence[ColumnElement] | None = None,
        order_by: Sequence[UnaryExpression] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[T]:
        base_select = select(self._model)
        query = self._build_query(
            query=base_select,
            conditions=conditions,
            order_by=order_by,
            limit=limit,
            offset=offset,
        )
        result = await self._session.execute(query)
        return list(result.scalars().all()) or []  # type: ignore[return-value]


class StroedFileSqlRepository(SqlBaseRepository):

    def __init__(self, session: AsyncSession = Depends(dependency_session)):
        super().__init__(StoredFile, session)
        self._model: type[StoredFile]

    async def list(self):
        return await self._get_by_args(order_by=(self._model.created_at.desc(),))


class AlertsSqlRepository(SqlBaseRepository):

    def __init__(self, session: AsyncSession = Depends(dependency_session)):
        super().__init__(Alert, session)
        self._model: type[Alert]

    async def list(self):
        return await self._get_by_args(order_by=(self._model.created_at.desc(),))


class FileDirRepository:

    def __init__(self, dir: Path):
        self._dir = dir
        self._has_dir()

    @classmethod
    def as_depends(cls, settings: Settings = Depends(get_settings)) -> Self:
        return cls(settings.storage_dir)

    def _has_dir(self):
        if not self._dir.is_dir():
            raise FileNotFoundError(f"Directory {self._dir} not found")

    def get(self, file_name: str) -> Path | None:
        path = self._dir / file_name
        return path if path.is_file() else None

    def remove(self, file_name: str) -> None:
        path = self._dir / file_name
        path.unlink()

    def create(self, file_name: str, content: bytes) -> Path:
        path = self._dir / file_name
        path.write_bytes(content)
        return path

    def get_content(self, file_name: str) -> str:
        path = self._dir / file_name
        return path.read_text(encoding="utf-8", errors="ignore")

    def get_bytes(self, file_name: str) -> bytes:
        path = self._dir / file_name
        return path.read_bytes()
