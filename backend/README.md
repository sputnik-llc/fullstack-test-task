# Бэкенд

```bash
uv sync --locked
uv run --env-file ../.env.dev web --reload
uv run --env-file ../.env.dev worker --loglevel=info
uv run --env-file ../.env.dev alembic upgrade head
```


## Структура `src/app`

- `cmd` — запуск API и воркера.
- `web` — FastAPI, роутеры, схемы и зависимости; `lifespan` создаёт сервисы и закрывает БД.
- `services` — анализатор, обработчики файлов/алертов и сервисы приложения.
- `repositories` — запросы и сохранение данных в PostgreSQL.
- `storage` — чтение, запись и удаление объектов через асинхронный S3-клиент `aiobotocore`.
- `db` — модели, `Database` и сессии SQLAlchemy.
- `worker` — задачи Celery; `Worker` владеет ресурсами процесса, зависимости создаются при его старте.
- `config.py` — настройки.
