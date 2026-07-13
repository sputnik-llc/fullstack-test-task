import os

os.environ.setdefault("POSTGRES_USER", "postgres")
os.environ.setdefault("POSTGRES_PASSWORD", "postgres")
os.environ.setdefault("POSTGRES_DB", "test")
os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("PGPORT", "5433")

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.alerts.repository import AlertRepository
from src.api.deps import get_alert_repository, get_file_service
from src.app import app
from src.core.config import get_db_url
from src.files.repository import FileRepository
from src.files.service import FileService
from src.files.storage import FileStorage
from src.models import Base


@pytest_asyncio.fixture
async def client(
    session: AsyncSession,
    storage: FileStorage,
    monkeypatch,
) -> AsyncGenerator[AsyncClient]:
    def override_file_service() -> FileService:
        return FileService(
            session=session,
            repository=FileRepository(session),
            storage=storage,
        )

    def override_alert_repository() -> AlertRepository:
        return AlertRepository(session)

    monkeypatch.setattr("src.api.files.enqueue_file_processing", lambda _: None)
    app.dependency_overrides[get_file_service] = override_file_service
    app.dependency_overrides[get_alert_repository] = override_alert_repository

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def storage(tmp_path) -> FileStorage:
    return FileStorage(tmp_path)

@pytest.fixture
def sample_file():
    return "report.txt"


@pytest_asyncio.fixture
async def session(engine) -> AsyncGenerator[AsyncSession]:
    session_maker = async_sessionmaker(engine, expire_on_commit=False)

    async with session_maker() as session:
        yield session
        await session.rollback()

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