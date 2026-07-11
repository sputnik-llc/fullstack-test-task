"""Pytest fixtures: isolated storage, DB cleanup, ASGI client, enqueue mock."""

from __future__ import annotations

import os
import shutil
from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

# Env must be set before Settings/engine are used in fixtures.
_DEFAULT_HOST = os.getenv("TEST_POSTGRES_HOST", os.getenv("POSTGRES_HOST", "127.0.0.1"))
_DEFAULT_PORT = os.getenv("TEST_POSTGRES_PORT", os.getenv("POSTGRES_PORT", "5433"))
# Inside docker-compose network the service is backend-db:5432.
if Path("/.dockerenv").exists() or os.getenv("POSTGRES_HOST") == "backend-db":
    _DEFAULT_HOST = os.getenv("POSTGRES_HOST", "backend-db")
    _DEFAULT_PORT = os.getenv("POSTGRES_PORT", "5432")

os.environ.setdefault("POSTGRES_USER", "postgres")
os.environ.setdefault("POSTGRES_PASSWORD", "postgres")
os.environ.setdefault("POSTGRES_DB", "test")
os.environ["POSTGRES_HOST"] = _DEFAULT_HOST
os.environ["POSTGRES_PORT"] = str(_DEFAULT_PORT)
os.environ["PGPORT"] = str(_DEFAULT_PORT)
os.environ.setdefault("CELERY_BROKER_URL", "redis://localhost:6379/0")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("LOG_LEVEL", "WARNING")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:3000")


def _clear_settings_and_engine() -> None:
    from src.db import session as session_mod
    from src.settings import get_settings

    get_settings.cache_clear()
    session_mod._engine = None
    session_mod._session_factory = None


@pytest.fixture
def storage_dir(tmp_path: Path) -> Iterator[Path]:
    """Temporary storage directory bound to settings."""
    path = tmp_path / "files"
    path.mkdir(parents=True, exist_ok=True)
    os.environ["STORAGE_DIR"] = str(path)
    _clear_settings_and_engine()
    yield path
    shutil.rmtree(path, ignore_errors=True)
    _clear_settings_and_engine()


@pytest.fixture
def max_upload_bytes() -> Iterator[int]:
    """Lower upload limit for boundary tests (8 KiB)."""
    value = 8 * 1024
    previous = os.environ.get("MAX_UPLOAD_BYTES")
    os.environ["MAX_UPLOAD_BYTES"] = str(value)
    _clear_settings_and_engine()
    yield value
    if previous is None:
        os.environ.pop("MAX_UPLOAD_BYTES", None)
    else:
        os.environ["MAX_UPLOAD_BYTES"] = previous
    _clear_settings_and_engine()


@pytest.fixture
def settings(storage_dir: Path, max_upload_bytes: int):
    from src.settings import Settings, get_settings

    _clear_settings_and_engine()
    cfg = get_settings()
    assert Path(cfg.storage_dir) == storage_dir
    assert cfg.max_upload_bytes == max_upload_bytes
    return cfg


@pytest_asyncio.fixture
async def engine(settings) -> AsyncIterator[AsyncEngine]:
    from src.db.session import create_engine, dispose_engine

    eng = create_engine(settings)
    # Bind process singleton used by deps if anything touches it.
    import src.db.session as session_mod

    session_mod._engine = eng
    session_mod._session_factory = async_sessionmaker(eng, expire_on_commit=False)
    yield eng
    await dispose_engine()


@pytest_asyncio.fixture
async def db_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest_asyncio.fixture
async def clean_db(engine: AsyncEngine) -> AsyncIterator[None]:
    """Truncate domain tables before and after each test."""
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE TABLE alerts, files RESTART IDENTITY CASCADE"))
    yield
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE TABLE alerts, files RESTART IDENTITY CASCADE"))


@pytest.fixture
def enqueue_calls() -> list[str]:
    return []


@pytest.fixture
def enqueue_ok(enqueue_calls: list[str]) -> Callable[..., None]:
    def _enqueue(*, file_id: str) -> None:
        enqueue_calls.append(file_id)

    return _enqueue


@pytest.fixture
def enqueue_fail() -> Callable[..., None]:
    def _enqueue(*, file_id: str) -> None:
        raise RuntimeError(f"broker down for {file_id}")

    return _enqueue


@pytest_asyncio.fixture
async def app(settings, engine: AsyncEngine, clean_db, enqueue_ok, monkeypatch: pytest.MonkeyPatch):
    """FastAPI app with mocked Celery enqueue and isolated storage/DB."""
    from src.api.deps import db_session
    from src.application import create_app
    from src.db.session import get_session_factory

    monkeypatch.setattr("src.api.routes_files.enqueue_file_pipeline", enqueue_ok)
    monkeypatch.setattr("src.worker.jobs.enqueue_file_pipeline", enqueue_ok)

    application = create_app()

    async def _override_db() -> AsyncIterator[AsyncSession]:
        factory = get_session_factory()
        async with factory() as session:
            yield session

    application.dependency_overrides[db_session] = _override_db
    yield application
    application.dependency_overrides.clear()


@pytest_asyncio.fixture
async def client(app) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def make_upload() -> Callable[..., tuple[str, bytes, str]]:
    """Build (filename, content, content_type) tuples for multipart."""

    def _make(
        *,
        name: str = "note.txt",
        content: bytes = b"hello world\n",
        content_type: str = "text/plain",
    ) -> tuple[str, bytes, str]:
        return name, content, content_type

    return _make


async def upload_file(
    client: AsyncClient,
    *,
    title: str = "Demo",
    filename: str = "note.txt",
    content: bytes = b"hello world\n",
    content_type: str = "text/plain",
) -> Any:
    """POST /files helper."""
    return await client.post(
        "/files",
        data={"title": title},
        files={"file": (filename, content, content_type)},
    )


def unique_title(prefix: str = "file") -> str:
    return f"{prefix}-{uuid4().hex[:8]}"
