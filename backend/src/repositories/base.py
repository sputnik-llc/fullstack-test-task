from pydantic import BaseModel
from sqlalchemy import delete
from sqlalchemy import insert
from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from databases.pg import Base


class BaseRepository:
    def __init__(self, session: AsyncSession, model: Base):
        self.session = session
        self.model = model

    async def get_all(self) -> list[Base]:
        result = await self.session.execute(select(self.model))
        return result.scalars().all()

    async def create(self, schema: BaseModel, commit: bool = True) -> Base:
        result = await self.session.execute(
            insert(self.model)
            .values(schema.model_dump())
            .returning(self.model)
        )
        if commit:
            await self.session.commit()
        return result.scalar()

    async def update(
        self,
        db_obj: int,
        update_data: BaseModel,
        ecxclude_unset: bool = False,
        commit: bool = True,
    ) -> Base:
        if isinstance(update_data, BaseModel):
            update_data = update_data.model_dump(exclude_unset=ecxclude_unset)

        stmt = (
            update(self.model)
            .where(self.model.id == db_obj.id)
            .values(**update_data)
            .returning(self.model)
        )
        res = await self.session.execute(stmt)
        obj = res.scalars().first()
        if commit:
            await self.session.commit()
            await self.session.refresh(obj)
        return obj

    async def remove(self, obj_id) -> None:
        await self.session.execute(
            delete(self.model).where(self.model.id == obj_id)
        )
        await self.session.commit()

    async def get_by_id(self, obj_id: int) -> Base | None:
        result = await self.session.execute(
            select(self.model).where(self.model.id == obj_id)
        )
        return result.scalar()
