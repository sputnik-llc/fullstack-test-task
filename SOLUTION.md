# Solution — Fullstack test task (file-sharing service)

This document walks through what was changed, **why**, and what was deliberately
left alone. It is meant to be read alongside the diff.

> Public contract is preserved: the same endpoints, request/response shapes and
> the original `docker compose -f docker-compose.dev.yml up` +
> `docker exec -it backend alembic upgrade head` flow keep working. Front:
> http://localhost:3000/test · API docs: http://localhost:8000/docs.

---

## TL;DR

| Area | Before | After |
|------|--------|-------|
| Backend layout | 5 flat files (`app/models/schemas/service/tasks`) | Layered: `core / db / repositories / services / storage / schemas / tasks / api` |
| Config | `os.environ.get(...)` in 2 files, 2 engines, `DB_URL` rebuilt twice | One `Settings` (`pydantic-settings`), one engine, DI sessions |
| Upload | `await upload_file.read()` — whole file in RAM, no size limit | Streamed to disk in 1 MiB chunks, hard size cap |
| Processing | 3 Celery tasks chained via `.delay()` + a global event-loop hack | **1 task, 1 transaction** (the “non-obvious” optimization) |
| Errors | `HTTPException` thrown from the DB/service layer | Domain exceptions, mapped to HTTP at the API edge |
| DELETE | **500 for any scanned file** (FK had no `ON DELETE`) | `ON DELETE CASCADE` + regression test |
| Observability | none | `/health`, `X-Request-ID`, structured logs, graceful shutdown |
| Frontend | one 400-line `"use client"` component | feature layers (`shared/api`, `features/{files,alerts}`), thin page |
| Tests | none | 24 tests (rules, storage, scan, API, health) |
| Infra | broken frontend image build, no healthchecks | fixed Dockerfile, healthchecks, restart policies, CI, Makefile |

---

## Requirements → what was delivered

1. **Refactor the backend without breaking business logic + propose an architecture.**
   → Layered architecture (see below), DI, single config, domain errors, `/health`,
   logging, graceful shutdown. Status machine (`uploaded → processing →
   processed | failed`), scan rules, alert levels and metadata fields are
   **identical** to the original.
2. **(Extra) Non-obvious optimization.** → Collapsed the 3-step Celery pipeline
   into a single transactional task; uploads now stream with a size cap.
3. **(Extra) Split the frontend into layers.** → `shared` + `features` split,
   `useFiles`/`useAlerts` hooks, API client, thin `page.tsx`.

---

## Bugs found & fixed

These are defects in the original (not just style) — caught mostly by actually
running the stack.

| # | Bug | Fix |
|---|-----|-----|
| 1 | `service.get_file_path()` / `service.create_alert()` were dead code; `download` re-implemented the path logic | Removed; single source in `LocalStorage` + `file_service` |
| 2 | `create_file` loaded the whole upload into memory and accepted unlimited size | `LocalStorage.save_upload` streams in 1 MiB chunks, aborts at the cap |
| 3 | Scan pipeline = 3 tasks × (own session + `SELECT` + commit) + 3 broker hops | One task, one session, one transaction |
| 4 | Async SQLAlchemy was driven inside the sync Celery worker via a **module-global event loop** (shared, fragile) | Per-task `asyncio.run` + `NullPool` worker engine (asyncpg connections are loop-bound) |
| 5 | **`DELETE /files/{id}` returned 500 for any scanned file** — `alerts.file_id` FK had no `ON DELETE`, so deleting a file with alerts raised `IntegrityError` | `ON DELETE CASCADE` (model + migration `b3c4d5e6f7a8`); FK enforced in tests |
| 6 | Frontend `Dockerfile` did `COPY --from=builder /app/.env.production` for a file that is never produced → **the image build failed** | Removed the line |
| 7 | `http://localhost:8000` hardcoded 4× in the frontend | `NEXT_PUBLIC_API_URL` + one `apiFetch` client |
| 8 | Favicon `<link href="/public/favicon.ico">` — wrong path (and not basePath-aware) | `app/icon.ico` convention (auto-prefixed with `basePath`) |
| 9 | Postgres volume mounted at `/var/lib/postgresql/data` — `postgres:18+` refuses that and won’t start | Mounted at the parent `/var/lib/postgresql` (pg18+ uses `<pg>/data` subdirs) |
| 10 | No healthchecks → `alembic upgrade head` right after `up` raced a not-ready DB | Postgres + Redis healthchecks; `depends_on: service_healthy` |
| 11 | Celery worker didn’t depend on Redis | Added `depends_on: backend-redis` |
| 12 | Metadata extraction read the whole file into RAM | Bounded reads (`metadata_read_limit_bytes`) |

---

## Backend architecture

```
src/
  core/        config.py (Settings), exceptions.py (DomainError…), logging.py
  db/          base.py (Base), models.py (StoredFile, Alert), session.py (engine + get_session)
  repositories/ file_repository.py, alert_repository.py     # SQL only; never commit
  services/     file_service.py, scan_service.py, scan_rules.py (pure), alert_service.py
  storage/      local_storage.py                            # swap-friendly FS abstraction
  schemas/      files.py, alerts.py                          # Pydantic I/O models
  tasks/        celery_app.py, tasks.py (one task: process_uploaded_file)
  api/          deps.py (DI), errors.py (DomainError → HTTP), v1/{files,alerts}.py
  app.py        create_app(): lifespan, CORS, request-id, routers, /health
```

**Direction of dependencies:** `api → services → repositories → db`; `services →
storage`, `services → scan_rules`. FastAPI/HTTP concepts live only in `api/`;
business logic never imports them. Domain errors (`NotFoundError`,
`FileTooLargeError`, …) are raised by services and translated to HTTP responses
in `api/errors.py`.

`scan_rules.py` is deliberately pure (no DB, no async): the threat heuristics
and metadata extraction are plain functions over primitives, so they are trivial
to unit-test and reusable from anywhere.

---

## The “non-obvious” optimization

A single uploaded file used to trigger **three** Celery tasks:

```
scan_file_for_threats.delay(id)  →  extract_file_metadata.delay(id)  →  send_file_alert.delay(id)
```

Each task opened its **own** DB session, re-fetched the same row by id, and
committed — i.e. per file: **3 broker round-trips, 3 sessions, 3 `SELECT`s,
3 `COMMIT`s**. They were always sequential, so the whole thing collapses into
one function:

```python
# src/services/scan_service.py — scan + metadata + alert in ONE transaction
async def process_file(session, storage, file_id, settings): ...
```

```python
# src/tasks/tasks.py — one Celery task
@celery_app.task(name="src.tasks.tasks.process_uploaded_file")
def process_uploaded_file(file_id: str) -> None:
    asyncio.run(_process_uploaded_file(file_id))
```

Bonus: the old code drove async SQLAlchemy inside the **sync** Celery worker
through a hand-rolled, module-global event loop (`run_in_worker_loop`). That
pattern is fragile (shared loop state, loop-bound asyncpg connections). The new
worker runs each task under a fresh `asyncio.run` and uses a `NullPool` engine,
so no connection is ever reused across loops — the hack is gone entirely.

**Related robustness win:** `create_file` previously did
`await upload_file.read()` (whole file buffered). `LocalStorage.save_upload`
now streams in 1 MiB chunks and rejects oversize uploads mid-stream, so memory
stays flat regardless of file size.

---

## Frontend architecture (layered)

```
src/
  shared/
    api/client.ts      # apiFetch + API_BASE_URL (NEXT_PUBLIC_API_URL) + ApiError
    lib/{format,badges}.ts
  features/
    files/   { api.ts, types.ts, hooks.ts (useFiles), components/{FilesTable,UploadFileModal,EditFileModal} }
    alerts/  { api.ts, types.ts, hooks.ts (useAlerts), components/AlertsTable }
  app/
    layout.tsx         # favicon via app/icon.ico
    page.tsx           # thin composition of hooks + components
```

Each layer has one job: `shared/api` owns transport; `features/<x>/api` owns the
endpoint calls; `hooks` own state + side-effects (including **polling while any
file is still processing**); `components` are presentational. `page.tsx` just
wires them together and owns modal state.

Improvements shipped along the way: **polling** for async scan status, **Delete**
(with confirm) and **Edit title** wired to the existing `DELETE`/`PATCH`
endpoints, scan **metadata** shown in the table, and a fixed favicon.

---

## Decision log (ADRs)

- **ADR-001 — Layered (clean/ports) architecture, not hexagonal.** Full
  domain/`application`/`infrastructure` ports-and-adapters would be overkill for
  an MVP of this size; a pragmatic `api/services/repositories` split keeps the
  dependency arrow pointing inward without ceremony.
- **ADR-002 — One Celery task instead of `celery.chain(...)`.** The three steps
  are always sequential and share one aggregate (the file row), so a single
  transactional task is both simpler and faster. A `chain` would preserve the
  extra broker hops for no benefit.
- **ADR-003 — Keep async SQLAlchemy in the worker (`NullPool` + `asyncio.run`)
  rather than switching the worker to a sync driver (`psycopg`).** This reuses
  the **same** async repositories from the API (DRY) and avoids a second driver
  dependency; `NullPool` keeps per-task loops safe.
- **ADR-004 — `ON DELETE CASCADE` rather than deleting alerts in the service.**
  Cascade makes the data model correct regardless of who deletes the row;
  service-level deletion would only fix our endpoint, not the constraint.
- **ADR-005 — `Settings` via `pydantic-settings`, not bare `os.environ`.**
  Validation, typed access and a single source of truth outweigh the one extra
  dependency.

---

## Run & test

```bash
# full stack (API :8000, worker, Postgres, Redis, frontend :3000)
docker compose -f docker-compose.dev.yml up -d --build
docker exec -it backend alembic upgrade head

# backend checks (no Docker needed)
cd backend
uv sync
uv run ruff check . && uv run ruff format --check .
uv run mypy src
uv run pytest -q

# frontend
cd frontend
npm ci && npm run build
```

A `Makefile` wraps the common ones (`make up`, `make migrate`, `make backend-test`, …).

CI (`.github/workflows/ci.yml`) runs backend lint/type/test and frontend build on
every push/PR.

---

## What was deliberately **not** done (scope discipline)

- No auth / multi-tenancy, no S3 storage backend, no real AV scanner — the scan
  is a heuristic by design (matches the original).
- No pagination query params on the list endpoints (kept the contract identical;
  the repositories already accept `limit/offset` for when it’s needed).
- No Celery beat / retries config — out of scope for an MVP; the single task is
  idempotent enough to retry manually.
- Frontend stays on the existing Bootstrap stack rather than migrating the UI
  library.
