# Бэкенд

Из каталога `backend`, с настроенными подключениями к PostgreSQL и Redis:

```bash
uv sync --locked
uv run --env-file ../.env.dev web --reload
uv run --env-file ../.env.dev worker --loglevel=info
uv run --env-file ../.env.dev alembic upgrade head
```

Для запуска на хосте замените Docker-имена сервисов в настройках подключения на доступные адреса. Запуск через Compose описан в [основном README](../README.md).

## Структура `src/app`

- `cmd` — запуск API и воркера.
- `web` — приложение FastAPI, роутеры и схемы.
- `services` — операции с файлами и алертами.
- `db` — модели и сессии SQLAlchemy.
- `worker` — приложение и задачи Celery.
- `config.py` — настройки.
