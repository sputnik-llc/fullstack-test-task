import asyncio

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import src.storage as storage_module
from src.app import app
from src.core.config import settings
from src.core.database import get_session
from src.models import Base
from src.tasks import process_file

TEST_DB_NAME = "test_pytest"
_BASE = settings.database_url.rsplit("/", 1)[0]
_ADMIN_URL = f"{_BASE}/postgres"
TEST_DB_URL = f"{_BASE}/{TEST_DB_NAME}"


@pytest.fixture(scope="session", autouse=True)
def _create_schema():
    """Create a dedicated test database and its schema once per session."""

    async def setup() -> None:
        admin = create_async_engine(_ADMIN_URL, isolation_level="AUTOCOMMIT")
        async with admin.connect() as conn:
            exists = await conn.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": TEST_DB_NAME},
            )
            if not exists:
                await conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
        await admin.dispose()

        engine = create_async_engine(TEST_DB_URL)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
        await engine.dispose()

    asyncio.run(setup())
    yield


@pytest_asyncio.fixture
async def engine():
    e = create_async_engine(TEST_DB_URL)
    yield e
    await e.dispose()


@pytest_asyncio.fixture(autouse=True)
async def _clean(engine):
    """Wipe tables after each test to keep them isolated."""
    yield
    async with engine.begin() as conn:
        await conn.execute(text("DELETE FROM alerts"))
        await conn.execute(text("DELETE FROM files"))


@pytest_asyncio.fixture
async def session(engine):
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as s:
        yield s


@pytest.fixture
def storage(tmp_path, monkeypatch):
    """Point the shared file storage at a temp dir for the test."""
    monkeypatch.setattr(storage_module.file_storage, "_base_dir", tmp_path)
    return storage_module.file_storage


@pytest_asyncio.fixture
async def client(engine, storage, monkeypatch):
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_session():
        async with maker() as s:
            yield s

    app.dependency_overrides[get_session] = override_get_session
    # The pipeline is tested directly; here we only assert the HTTP contract.
    monkeypatch.setattr(process_file, "delay", lambda *args, **kwargs: None)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c

    app.dependency_overrides.clear()
