# Архитектура

## Цель

Рефакторинг baseline-MVP файлообменника **без изменения бизнес-правил и публичных API-путей**.  
Дополнительно: одна фоновая pipeline-задача, безопасный stream-upload, лимиты Docker, слои frontend, live-обновление статусов в UI, интеграционные/unit-тесты backend.

---

## Backend: слои

```text
api/           HTTP-роуты, валидация входа, коды ответов
use_cases/     оркестрация (CRUD, pipeline)
data/          SQLAlchemy-запросы с projection-колонками
entities/      ORM-таблицы
dto/           Pydantic request/response
storage/       диск (stream, path safety)
scan/          pure-правила проверки (без I/O)
worker/        Celery app + одна job
db/            engine / sessions
settings.py    конфигурация из env
errors.py      доменные исключения
http_errors.py domain → HTTP (в т.ч. безопасная сериализация 422)
```

### Оптимизация pipeline

**Было (baseline):** 3 Celery-задачи `scan → metadata → alert`  
= 3 hop в Redis + 3 DB session + 3 load по PK.

**Стало:** одна задача `jobs.process_uploaded_file`  
([worker/jobs.py](backend/src/worker/jobs.py) → [use_cases/pipeline.py](backend/src/use_cases/pipeline.py)):

1. `processing`
2. scan (эвристики)
3. metadata (с лимитом чтения)
4. alert (`info` / `warning` / `critical`)
5. retries с exponential backoff; после исчерпания — `failed` + critical alert

**Бизнес-исходы не менялись:**

| Область | Значения |
|---|---|
| `processing_status` | `uploaded` → `processing` → `processed` / `failed` |
| `scan_status` | `clean` / `suspicious` / `failed` (`null` до обработки) |
| scan rules | extension ∈ `{.exe,.bat,.cmd,.sh,.js}`, size > 10 MiB, pdf mime mismatch |
| alerts | `info` (успех), `warning` (suspicious), `critical` (failed) |

Идемпотентность: если уже `processed` и alert есть → noop.

### Доступ к данным

- List/get API выбирают только колонки `FileItem` / `AlertItem` (**без** `stored_name`)
- Download / delete / worker — узкие projection с `stored_name` при необходимости
- Индексы: `files.created_at`, `alerts.created_at`, `alerts.file_id`
- `alerts.file_id` FK: **ON DELETE CASCADE**

### Upload / защита от DoS

- Потоковая запись (chunk 64 KiB), лимит `MAX_UPLOAD_BYTES` (по умолчанию 50 MiB)
- Oversize → **413** + cleanup partial
- Empty → **400**
- Ошибка записи → **500** (без internals) + unlink partial
- Path resolve через basename — anti path-traversal
- Resumable protocol нет; обрыв соединения чистит partial

### HTTP-ошибки

| Domain | HTTP |
|---|---|
| ResourceNotFoundError | 404 |
| EmptyUploadError | 400 |
| PayloadTooLargeError | 413 |
| ValidationDomainError | 422 |
| RequestValidationError | 422 (JSON-safe: Exception в `ctx` → string) |
| StorageIOError / AppError / unhandled | 500, detail без internals |

### Auth

Без токенов / JWT. Demo открыт в LAN; hardening: path safety, лимиты, CORS, log hygiene.

---

## Frontend: слои

```text
config/     API_BASE_URL
types/      DTO (FileItem, AlertItem)
api/        HTTP-клиент + resource methods
hooks/      useDashboardData (load + polling), useFileUpload
components/ presentational UI
app/page    только composition
```

### UX: live-статусы (polling)

После upload worker обновляет БД за сотни мс, а UI раньше делал **один** `loadData` → «залипал» на `uploaded` / UI-`pending`.

**Сейчас** ([useDashboardData.ts](frontend/src/hooks/useDashboardData.ts)):

- silent refresh после upload (без spinner таблиц)
- polling **1.5 s**, пока есть файлы в `uploaded` | `processing`
- kickoff **400 ms**, safety stop **120 s**
- coalesce concurrent loads (очередь silent refresh)
- индикатор в header: «Идёт фоновая обработка…»

### basePath

- `basePath: '/test'` — контракт задания, **сохранён**
- redirect `/` → `/test` (`basePath: false`) — удобный вход с корня  
  ([next.config.ts](frontend/next.config.ts))

---

## Docker / ops

- Код **копируется в образ** (`COPY`) — основной reproducible-запуск
- Dev compose **bind-mount** `./backend` для uvicorn `--reload` (DX, не «логика снаружи»)
- Бинарники upload — named volume **`file-storage`**, общий API ↔ worker
- `deploy.resources` limits (memory/CPU) на сервисах
- Postgres host `127.0.0.1:5433→5432`, healthchecks, alpine images
- Entrypoint:
  1. wait Postgres + Redis (`nc`)
  2. `alembic upgrade head` **только API**
  3. start uvicorn / celery
- `restart: always` — подъём после reboot Docker Desktop

---

## Тесты backend

```text
tests/conftest.py              fixtures: temp storage, truncate DB, ASGI client, mock enqueue
tests/test_api_endpoints.py    все HTTP-эндпоинты, валидация, 400/413/404/422/204
tests/test_pipeline.py         clean / suspicious / missing disk / idempotent
tests/test_storage.py          stream, empty, oversize, sanitize name, path safety
tests/test_scan_rules.py       границы порогов и комбинации rules
tests/test_use_cases_files.py  create/update/delete, soft-fail enqueue
tests/test_http_errors.py      матрица domain → HTTP
tests/test_dto_validation.py   FileUpdate / title normalize
tests/test_columns.py          projection ≡ DTO, stored_name только где нужен
```

Запуск (в контейнере API или локально с dev-extra):

```bash
cd backend
uv sync --extra dev
# Postgres доступен (compose: backend-db)
POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=5433 PGPORT=5433 uv run pytest
```

---

## Запуск стека

```bash
docker compose -f docker-compose.dev.yml up --build
```

| URL | Назначение |
|---|---|
| http://localhost:3000/ | redirect → `/test` |
| http://localhost:3000/test | UI |
| http://localhost:8000/docs | OpenAPI |
| http://localhost:8000/health | liveness |

---

## Что сознательно не меняли

- Публичные path API и wire-format статусов (строки)
- `basePath: '/test'`
- Бизнес-правила scan / alert levels
- Auth (нет в ТЗ)

## Возможные следующие шаги

- StrEnum для статусов (БД остаётся `String`)
- UI rename/delete (API уже есть)
- reprocess endpoint для «застрявших» `uploaded`
- non-root Celery user
