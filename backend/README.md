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
- `services` — анализатор, обработчики файлов/алертов и HTTP-сервисы.
- `repositories` — запросы и сохранение данных в PostgreSQL.
- `storage` — чтение содержимого из локального хранилища.
- `db` — модели, `Database` и сессии SQLAlchemy.
- `worker` — задачи Celery; `Worker` владеет ресурсами процесса, зависимости создаются при его старте.
- `config.py` — настройки.
