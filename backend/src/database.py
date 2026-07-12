from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.config import get_db_url

engine = create_async_engine(get_db_url())

async_session_maker = async_sessionmaker(
    engine,
    expire_on_commit=False,
)
