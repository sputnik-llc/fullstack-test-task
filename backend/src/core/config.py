import os
from pathlib import Path

from pydantic import BaseModel


class Settings(BaseModel):
    postgres_user: str
    postgres_password: str
    postgres_host: str
    postgres_db: str
    pgport: int
    redis_url: str

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.pgport}/{self.postgres_db}"
        )

    @property
    def storage_dir(self) -> Path:
        return Path(__file__).resolve().parents[2] / "storage" / "files"


def load_settings() -> Settings:
    return Settings(
        postgres_user=os.environ["POSTGRES_USER"],
        postgres_password=os.environ["POSTGRES_PASSWORD"],
        postgres_host=os.environ["POSTGRES_HOST"],
        postgres_db=os.environ["POSTGRES_DB"],
        pgport=int(os.environ["PGPORT"]),
        redis_url=os.environ.get("REDIS_URL", "redis://backend-redis:6379/0"),
    )


settings = load_settings()
