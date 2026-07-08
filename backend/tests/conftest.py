"""Shared test fixtures.

The API is exercised through httpx's ASGI transport against an isolated SQLite
database (no Postgres/Docker needed), with the storage, session and scan-enqueue
dependencies overridden. Domain/scan logic is tested directly against its own
session + a temp storage dir.
"""

from __future__ import annotations

import io
from collections.abc import AsyncIterator, Callable

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.api.deps import get_scan_enqueue, get_session, get_storage
from src.app import create_app
from src.db.base import Base
from src.db.models import Alert, StoredFile  # noqa: F401 (register on metadata)
from src.storage.local_storage import LocalStorage


@pytest_asyncio.fixture
async def engine(tmp_path):
    # File-based (not :memory:) so connections from different sessions share data.
    eng = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}", future=True)

    # Enforce foreign keys so cascade/restrict behavior matches Postgres.
    @event.listens_for(eng.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def session_maker(engine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest_asyncio.fixture
async def session(session_maker) -> AsyncIterator[AsyncSession]:
    async with session_maker() as s:
        yield s


@pytest.fixture
def storage(tmp_path) -> LocalStorage:
    return LocalStorage(tmp_path / "storage")


@pytest.fixture
def enqueued() -> Callable[[str], None]:
    calls: list[str] = []

    def _enqueue(file_id: str) -> None:
        calls.append(file_id)

    _enqueue.calls = calls  # type: ignore[attr-defined]
    return _enqueue


@pytest_asyncio.fixture
async def client(engine, session_maker, storage, enqueued) -> AsyncIterator[AsyncClient]:
    app = create_app()

    async def get_session_override() -> AsyncIterator[AsyncSession]:
        async with session_maker() as s:
            yield s

    app.dependency_overrides[get_session] = get_session_override
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_scan_enqueue] = lambda: enqueued

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


def make_upload(data: bytes, name: str = "note.txt"):
    from starlette.datastructures import UploadFile

    return UploadFile(filename=name, file=io.BytesIO(data))
