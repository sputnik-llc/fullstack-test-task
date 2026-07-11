#!/bin/sh
set -e

DB_HOST="${POSTGRES_HOST:-backend-db}"
DB_PORT="${POSTGRES_PORT:-${PGPORT:-5432}}"
REDIS_HOST="${REDIS_HOST:-backend-redis}"
REDIS_PORT="${REDIS_PORT:-6379}"

echo ">>> Waiting for PostgreSQL at ${DB_HOST}:${DB_PORT}..."
until nc -z "$DB_HOST" "$DB_PORT" 2>/dev/null; do
  echo "    Database not ready, retrying in 2s..."
  sleep 2
done
echo ">>> PostgreSQL is ready"

echo ">>> Waiting for Redis at ${REDIS_HOST}:${REDIS_PORT}..."
until nc -z "$REDIS_HOST" "$REDIS_PORT" 2>/dev/null; do
  echo "    Redis not ready, retrying in 2s..."
  sleep 2
done
echo ">>> Redis is ready"

# Migrations only in the API process to avoid races with celery workers
# Run migrations only for the API process (not for the Celery worker).
if [ "$1" = "uvicorn" ] || [ "${RUN_MIGRATIONS:-0}" = "1" ]; then
  echo ">>> Applying database migrations (alembic upgrade head)..."
  alembic upgrade head
  echo ">>> Migrations applied"
else
  echo ">>> Skipping migrations (not API process)"
fi

echo ">>> Starting: $*"
exec "$@"
