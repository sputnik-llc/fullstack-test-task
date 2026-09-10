import socket
from collections.abc import AsyncIterator, Callable, Iterator
from functools import lru_cache
from pathlib import Path

import psycopg
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from src.api.deps import get_dispatcher
from src.core.config import settings
from src.db.base import Base
from src.db.models import Alert, StoredFile  # noqa: F401 - регистрация моделей
from src.db.session import get_session
from src.main import create_app
from src.storage.base import FileStorage
from src.storage.local import LocalFileStorage
from src.storage.provider import get_storage

TEST_DATABASE = f"{settings.postgres_db}_autotests"


@lru_cache
def _db_host() -> str:
    try:
        socket.getaddrinfo(settings.postgres_host, settings.pgport)
    except socket.gaierror:
        return "localhost"
    return settings.postgres_host


def _sqlalchemy_dsn(driver: str, database: str) -> str:
    return (
        f"postgresql+{driver}://{settings.postgres_user}:{settings.postgres_password}"
        f"@{_db_host()}:{settings.pgport}/{database}"
    )


def _maintenance_dsn() -> str:
    return (
        f"host={_db_host()} port={settings.pgport} "
        f"user={settings.postgres_user} password={settings.postgres_password} dbname=postgres"
    )


@pytest.fixture(scope="session", autouse=True)
def test_database() -> Iterator[None]:
    with psycopg.connect(_maintenance_dsn(), autocommit=True) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{TEST_DATABASE}"')
        admin.execute(f'CREATE DATABASE "{TEST_DATABASE}"')

    engine = create_engine(_sqlalchemy_dsn("psycopg", TEST_DATABASE))
    Base.metadata.create_all(engine)
    engine.dispose()

    yield

    with psycopg.connect(_maintenance_dsn(), autocommit=True) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{TEST_DATABASE}"')


@pytest.fixture
def sync_session(test_database: None) -> Iterator[Session]:
    engine = create_engine(_sqlalchemy_dsn("psycopg", TEST_DATABASE))
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory() as session:
        yield session
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE files CASCADE"))
    engine.dispose()


@pytest.fixture
def committed_statuses(test_database: None) -> Iterator[Callable[[str], tuple[str, str]]]:
    engine = create_engine(_sqlalchemy_dsn("psycopg", TEST_DATABASE))

    def read(file_id: str) -> tuple[str, str]:
        with Session(engine) as session:
            item = session.get(StoredFile, file_id)
            assert item is not None
            return item.processing_status, item.scan_status

    yield read
    engine.dispose()


@pytest.fixture
def storage_dir(tmp_path: Path) -> Path:
    return tmp_path / "files"


@pytest.fixture
def storage(storage_dir: Path) -> FileStorage:
    return LocalFileStorage(storage_dir)


@pytest.fixture
def dispatched() -> list[str]:
    return []


@pytest.fixture
async def client(
    test_database: None,
    storage: FileStorage,
    dispatched: list[str],
) -> AsyncIterator[AsyncClient]:
    engine = create_async_engine(_sqlalchemy_dsn("asyncpg", TEST_DATABASE))
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_session() -> AsyncIterator[object]:
        async with factory() as session:
            yield session

    async def fake_dispatch(file_id: str) -> None:
        dispatched.append(file_id)

    app = create_app()
    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_dispatcher] = lambda: fake_dispatch

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http_client:
        yield http_client

    async with engine.begin() as connection:
        await connection.execute(text("TRUNCATE TABLE files CASCADE"))
    await engine.dispose()
