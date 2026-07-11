from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Single source of truth for configuration.

    Values come from the process environment (docker-compose injects them
    from .env.dev); defaults keep local runs working out of the box.
    """

    model_config = SettingsConfigDict(env_file=".env.dev", extra="ignore")

    # Postgres
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"
    postgres_db: str = "test"
    postgres_host: str = "backend-db"
    pgport: int = 5433

    # Celery / Redis broker
    celery_broker_url: str = "redis://backend-redis:6379/0"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.pgport}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor (overridable in tests via cache_clear)."""
    return Settings()


settings = get_settings()
