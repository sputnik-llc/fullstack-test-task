# Changelog

All notable changes to this project are listed here. The original task source is
preserved as the starting point; this log describes the refactor on top of it.

## [Unreleased] — refactor

### Backend
- Split the monolith (`app/models/schemas/service/tasks`) into a layered
  architecture: `core`, `db`, `repositories`, `services`, `storage`, `schemas`,
  `tasks`, `api`.
- Single `Settings` source of truth (`pydantic-settings`); dependency-injected
  async sessions; repositories own SQL, services own transactions.
- Domain exceptions mapped to HTTP at the API boundary; added `/health`,
  `X-Request-ID` middleware, structured logging and graceful shutdown.
- **Optimization:** collapsed the 3-step Celery pipeline (scan / metadata /
  alert) into a single transactional task and removed the global event-loop hack
  (per-task `asyncio.run` + `NullPool` worker engine).
- Streaming uploads with a size cap (replaces whole-file buffering).
- Added `greenlet` runtime dependency required by async SQLAlchemy.
- Migrations: query indexes (`a1b2c3d4e5f6`),
  `ON DELETE CASCADE` on `alerts.file_id` (`b3c4d5e6f7a8`).
- **Bugfix:** `DELETE /files/{id}` no longer returns 500 for scanned files.

### Frontend
- Split the single component into `shared` (api/lib) and `features/{files,alerts}`
  (api/types/hooks/components); `app/page.tsx` is now a thin composition.
- API base URL via `NEXT_PUBLIC_API_URL`; centralized `apiFetch` with typed errors.
- Polling while files are processing; Delete (confirm) and Edit-title wired to the
  existing endpoints; scan metadata shown in the table.
- Fixed the favicon (`app/icon.ico` convention, basePath-aware).

### Infrastructure
- Fixed the frontend image build (removed a `COPY` of a non-existent file).
- Added Postgres/Redis healthchecks, restart policies and correct `depends_on`.
- Mounted the Postgres volume at `/var/lib/postgresql` (required by `postgres:18+`).
- Added GitHub Actions CI, a `Makefile` and a `pre-commit` config.

### Tests
- `pytest` suite (24 tests): scan rules, storage, scan service, files API
  lifecycle + error cases, health — against an isolated SQLite DB.
