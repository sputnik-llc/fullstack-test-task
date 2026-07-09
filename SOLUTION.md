# Решение

Что я сделал и почему. Контракт не трогал: те же эндпоинты и схемы, запуск через `docker compose -f docker-compose.dev.yml up` + `docker exec -it backend alembic upgrade head`. Фронт на http://localhost:3000/test, доки на http://localhost:8000/docs.

## По задачам

**1. Рефакторинг бэкенда.** Монолит из `app/models/schemas/service/tasks` разбит на слои `core / db / repositories / services / storage / schemas / tasks / api`. Конфиг свёл в один `Settings` — раньше `os.environ` был размазан по двум файлам, а движок создавался дважды. Сессия приходит через Depends, репозитории только читают и пишут, сервисы владеют транзакциями, доменные исключения маппятся в HTTP на границе слоя. Добавил `/health`, request-id, логирование и graceful shutdown.

**2. Оптимизация.** Сканирование было тремя Celery-задачами, связанными через `.delay()`: каждая открывала свою сессию, заново доставала ту же строку и коммитила. На один файл уходило три прохода через брокер и три транзакции, хотя шаги всегда последовательны. Схлопнул в одну задачу с одной транзакцией. Заодно убрал самописный глобальный event-loop, через который async-SQLAlchemy гонялся внутри sync-воркера — теперь `asyncio.run` на каждую задачу и `NullPool`. Аплоад стримится на диск чанками с лимитом размера, а не грузится целиком в память.

**3. Слои фронтенда.** Один 400-строчный компонент разбит на `shared` (api-клиент, утилиты) и `features/{files,alerts}` (api/types/hooks/components), `page.tsx` стал тонкой композицией. Добавил polling, пока файлы в обработке, кнопки удаления и переименования (бэкенд для PATCH/DELETE уже был, но UI их не использовал), метаданные в таблице и починил favicon.

## Архитектура бэкенда

```mermaid
flowchart TD
    api["api/v1 — files, alerts<br/>deps · errors · /health"] --> svc["services<br/>file · scan · alert · scan_rules"]
    svc --> repo["repositories<br/>file · alert"]
    svc --> storage["storage<br/>LocalStorage"]
    repo --> db[("db — models · session")]
    svc -- "enqueue(file_id)" --> task["tasks<br/>process_uploaded_file"]
    task --> svc
```

Зависимости идут внутрь: `api → services → repositories → db`. HTTP живёт только в `api`, бизнес-логика его не импортирует. `scan_rules` — чистые функции без БД и async, поэтому правила сканирования тестятся тривиально и переиспользуются где угодно.

## Найденные баги

Главное поймал запуском, а не чтением кода.

| Баг | Было | Стало |
|---|---|---|
| `DELETE /files/{id}` → 500 для отсканированного файла | FK `alerts.file_id` без `ON DELETE`, `IntegrityError` | `ON DELETE CASCADE` + миграция + тест |
| Сборка образа фронта падала | `COPY .env.production` несуществующего файла | убрал строку |
| Postgres не стартовал | маунт на `/var/lib/postgresql/data`, а pg18+ требует родителя | `/var/lib/postgresql` |
| Аплоад грузил весь файл в память | `await upload_file.read()` | стриминг чанками + лимит размера |
| Хардкод `localhost:8000` в 4 местах | — | `NEXT_PUBLIC_API_URL` + один api-клиент |
| Favicon `/public/favicon.ico` | неверный путь, не учитывает basePath | конвенция `app/icon.ico` |
| Воркер не зависел от redis, healthchecks отсутствовали | гонка при старте, `alembic upgrade` мог пройти по неготовой БД | healthchecks + `depends_on: service_healthy` |

Заодно убрал мёртвый код (`get_file_path`, `create_alert` в старом `service.py`) и второй лишний движок.

## Решения

- **Один слой вместо hexagonal.** Полный ports-and-adapters для такого MVP — оверкилл. `api/services/repositories` достаточно, стрелка зависимостей всё равно смотрит внутрь.
- **Одна задача вместо `celery.chain`.** Шаги последовательны и работают с одним агрегатом (строка файла), лишние хопы через брокер ни к чему.
- **Async-SQLAlchemy в воркере через `NullPool`, а не sync-драйвер.** Переиспользую те же асинхронные репозитории, что в API, без второго драйвера. `NullPool` гарантирует, что соединение не живёт дольше своего event-loop.
- **Каскад на уровне БД, а не удаление алертов в сервисе.** Так модель корректна независимо от того, кто удаляет строку.
- **`pydantic-settings` вместо `os.environ`.** Валидация и типизация окупают одну лишнюю зависимость.

## Запуск и проверки

```bash
docker compose -f docker-compose.dev.yml up -d --build
docker exec -it backend alembic upgrade head
```

Бэкенд без Docker:
```bash
cd backend && uv sync
uv run ruff check . && uv run mypy src && uv run pytest -q
```

Фронтенд:
```bash
cd frontend && npm ci && npm run build && npm test
```

CI гоняет то же самое (`.github/workflows/ci.yml`), а `make verify` прогоняет lint + type + test бэкенда разом.

## Что НЕ делал

Скан — эвристика по задумке (как в оригинале), реальный AV не прикручивал. Auth, пагинация на эндпоинтах, Celery beat и ретраи — out of scope для MVP; репозитории уже принимают `limit/offset` на будущее. Лимита на количество загрузок нет (размер capped) — при необходимости rate-limit вешается поверх.
