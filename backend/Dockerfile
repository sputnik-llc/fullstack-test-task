FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_NO_DEV=1 \
    UV_PROJECT_ENVIRONMENT=/usr/local \
    PYTHONPATH=/backend

WORKDIR /backend

RUN apt-get update \
    && apt-get install -y --no-install-recommends netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
RUN uv lock && uv sync --no-dev

COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./
COPY entrypoint.sh /backend/entrypoint.sh
RUN chmod +x /backend/entrypoint.sh \
    && mkdir -p /backend/storage/files

EXPOSE 8000

ENTRYPOINT ["sh", "/backend/entrypoint.sh"]
