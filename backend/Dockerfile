FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1     PYTHONUNBUFFERED=1     UV_NO_DEV=1     UV_PROJECT_ENVIRONMENT=/usr/local     PYTHONPATH=/backend

WORKDIR /backend

COPY pyproject.toml ./
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
RUN uv lock && uv sync --no-dev

COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./

RUN mkdir -p /backend/storage/files

EXPOSE 8000
