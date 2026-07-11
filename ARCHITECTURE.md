# Architecture

## Goal

Refactor the baseline file-exchange MVP without changing business rules or public API paths. Optional optimizations: single background pipeline task, safer uploads, Docker resource limits, frontend layering.

## Backend layers

```
api/           HTTP routes, validation, status mapping
use_cases/     orchestration (CRUD, pipeline)
data/          SQLAlchemy queries with column projections
entities/      ORM tables
dto/           Pydantic request/response models
storage/       disk I/O (stream, path safety)
scan/          pure scan rules
worker/        Celery app + single job
db/            engine / sessions
settings.py    env configuration
errors.py      domain exceptions
http_errors.py domain → HTTP
```

### Pipeline optimization

Baseline used three Celery tasks (`scan → metadata → alert`): three broker hops, three DB sessions, three PK loads.

Now one task `jobs.process_uploaded_file` runs scan, metadata extraction, and alert creation in one worker job with retries for transient failures.

Business outcomes are unchanged:

- statuses: `uploaded` → `processing` → `processed` / `failed`
- scan: clean vs suspicious (extension / >10MB / pdf mime mismatch)
- alerts: critical / warning / info (including success info)

### Data access rules

- List/get API select only `FileItem` / `AlertItem` columns (no `stored_name` on API reads)
- Download/delete/worker use narrow queries that include `stored_name` when needed
- Indexes: `files.created_at`, `alerts.created_at`, `alerts.file_id`
- `alerts.file_id` FK uses `ON DELETE CASCADE`

### Upload / DoS baseline

- Streamed writes (chunks), max size from `MAX_UPLOAD_BYTES` (default 50 MiB)
- Oversize → 413 + partial cleanup
- Empty file → 400
- No resumable protocol; connection drop mid-upload cleans partial file

### Auth

No tokens / JWT. Demo is open on LAN; hardening is path safety, limits, CORS, log hygiene.

## Frontend layers

```
config/     API base URL
types/      DTO types
api/        HTTP client + resource methods
hooks/      dashboard load, upload form
components/ presentational UI
app/page    composition only
```

## Docker

- Code is **copied into the image** for reproducible runs.
- Dev compose also **bind-mounts** `./backend` for uvicorn `--reload`.
- Uploaded blobs live in a **named volume** `file-storage` shared by API and worker (not "code out of container").
- Resource limits via `deploy.resources` (memory/CPU) on every service.
- Postgres `127.0.0.1:5433→5432`, healthchecks, pinned alpine images.

## Running

```bash
docker compose -f docker-compose.dev.yml up --build
```

Startup (backend entrypoint, same idea as mail-manager / coffeestudio):
1. Wait for Postgres + Redis (`nc`)
2. `alembic upgrade head` (API container only)
3. Start uvicorn / celery

Containers use `restart: always` so Docker Desktop restarts the stack after reboot if it was running.

UI: http://localhost:3000/test  
API docs: http://localhost:8000/docs  
Health: http://localhost:8000/health
