## Тестовое задание на позицию Fullstack разработчика (Python + React)

**Вводные:**
1. Здесь представлен MVP проект файлообменника. Он позволяет загружать файлы, проверяет их на подозрительный контент и отправляет алерты;
2. Репозиторий содержит в себе бэкенд и фронтенд части;
3. В обоих частях присутствуют баги, неоптимизированный код, неудачные архитектурные решения.

**Задачи:**
1. Проведите рефакторинг бэкенда, не ломая бизнес-логики: предложите свое видение архитектуры и реализуйте его;
2. (Дополнительно) На бэкенде есть возможность неочевидной оптимизации - выполните ее;
3. (Дополнительно) Разбейте логику фронтенда на слои;

## Что сделано в этой ветке

- Backend разбит на слои: `api` / `use_cases` / `data` / `entities` / `storage` / `scan` / `worker`
- Неочевидная оптимизация: 3 Celery-задачи → 1 pipeline job
- Stream upload, лимит размера, cleanup partial, информативные логи, retries
- Projection-запросы (API не читает `stored_name`), индексы, CASCADE delete
- Frontend: types / api / hooks / components
- Docker: healthchecks, ports, resource limits, shared storage volume
- Подробности: [ARCHITECTURE.md](./ARCHITECTURE.md)

**Запуск (одной командой):**
1. `docker compose -f docker-compose.dev.yml up --build`

При старте backend entrypoint:
- ждёт PostgreSQL и Redis;
- накатывает `alembic upgrade head` (только API-контейнер, без гонки с worker);
- поднимает uvicorn / celery.

`restart: always` — контейнеры поднимаются снова при рестарте Docker Desktop (если стек уже был запущен).

Ручной `docker exec … alembic upgrade head` **не нужен** (оставлен только для отладки).

**Открыть фронт:** `http://localhost:3000/test`

**Открыть бэк:** `http://localhost:8000/docs`

**Health:** `http://localhost:8000/health`

**Тесты backend (локально):**
```bash
cd backend
uv sync --extra dev
uv run pytest
```

### Docker: код в контейнере или снаружи?

- **В образ** копируется исходный код (`COPY`) — основной способ запуска.
- В dev compose `./backend` **примонтирован** для hot-reload; это не «вынос логики наружу», а DX.
- Бинарные загрузки — в volume `file-storage`, общий для API и worker.
- Старт: wait DB/Redis → migrate → app (как в mail-manager / coffeestudio entrypoint).
