from pathlib import Path

from src.config import get_settings


def test_settings_build_database_url_from_environment(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("POSTGRES_USER", "user")
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret")
    monkeypatch.setenv("POSTGRES_DB", "files")
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_PORT", "6543")
    monkeypatch.setenv("CELERY_BROKER_URL", "redis://redis:6379/1")
    monkeypatch.setenv("STORAGE_DIR", "/tmp/uploads")
    monkeypatch.setenv("MAX_UPLOAD_SIZE", "1024")

    settings = get_settings()

    assert settings.database_url == "postgresql+asyncpg://user:secret@db:6543/files"
    assert settings.celery_broker_url == "redis://redis:6379/1"
    assert settings.storage_dir == Path("/tmp/uploads")
    assert settings.max_upload_size == 1024


def test_settings_falls_back_to_pgport(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.delenv("POSTGRES_PORT", raising=False)
    monkeypatch.setenv("PGPORT", "5433")

    assert get_settings().postgres_port == 5433

    get_settings.cache_clear()
