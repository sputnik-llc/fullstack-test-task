FROM python:3.14-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1 \
  UV_PROJECT_ENVIRONMENT=/usr/local
WORKDIR /backend

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
COPY pyproject.toml uv.lock ./

# Testing
FROM base AS dev
RUN uv sync --locked --dev
COPY src ./src

# Production
FROM base AS prod
ENV UV_NO_DEV=1
RUN uv sync --locked
COPY src ./src
