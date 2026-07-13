import os

os.environ.setdefault("POSTGRES_USER", "postgres")
os.environ.setdefault("POSTGRES_PASSWORD", "postgres")
os.environ.setdefault("POSTGRES_DB", "test")
os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("PGPORT", "5433")

import pytest
import pytest_asyncio
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from src.core.config import get_db_url
from src.files.storage import FileStorage
from src.models import Base


@pytest.fixture
def storage(tmp_path) -> FileStorage:
    return FileStorage(tmp_path)

@pytest.fixture
def sample_file():
    return "report.txt"

def create_tables(connection: Connection) -> None:
    Base.metadata.create_all(bind=connection)

def drop_tables(connection: Connection) -> None:
    Base.metadata.drop_all(bind=connection)

@pytest_asyncio.fixture
async def engine():
    test_database_url = get_db_url().set(database="test_pytest")
    test_engine = create_async_engine(test_database_url)

    async with test_engine.begin() as connection:
        await connection.run_sync(create_tables)

    yield test_engine

    async with test_engine.begin() as connection:
        await connection.run_sync(drop_tables)

    await test_engine.dispose()

def test_example(sample_file):
    assert sample_file == "report.txt"