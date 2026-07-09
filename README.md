# Тестовое задание на позицию Fullstack разработчика (Python + React)

MVP файлообменника: пользователь загружает файлы, backend сохраняет их, запускает фоновую проверку содержимого и показывает алерты по результатам обработки.

## Что изменено

- Backend разделен на слои: настройки, подключение к БД, файловое хранилище и бизнес-операции.
- Загрузка файлов переписана на потоковую запись чанками, без чтения всего файла в память.
- Celery использует единый `CELERY_BROKER_URL` из настроек.
- Docker-сборка backend стала многослойной и использует cache mount для `uv`.
- Добавлен `backend/.dockerignore`.
- `docker-compose.dev.yml` использует pinned образы Postgres/Redis, healthcheck для БД/Redis и корректный проброс Postgres `127.0.0.1:5433 -> 5432`.
- Frontend частично разнесен по слоям: доменные типы, API-клиент и форматирование вынесены из `page.tsx`.
- Исправлены сломанные русские строки в интерфейсе.

## Архитектура backend

- `src/config.py` читает переменные окружения и собирает URL БД/Redis.
- `src/database.py` создает async SQLAlchemy engine и session maker.
- `src/storage.py` отвечает за директорию хранения и потоковую запись upload-файлов.
- `src/service.py` содержит бизнес-операции над файлами и алертами.
- `src/tasks.py` содержит Celery-задачи сканирования, извлечения метаданных и отправки алертов.

## Запуск

```bash
docker compose -f docker-compose.dev.yml up -d
docker exec -it backend alembic upgrade head
```

Frontend: http://localhost:3000/test

Backend Swagger: http://localhost:8000/docs

## Тесты

```bash
cd backend
uv run pytest
```

```bash
cd frontend
npm test
```
