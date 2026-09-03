# Этап 1 — Исправление критических багов

Исправлены критические баги и проблемы конфигурации без изменения архитектуры и бизнес-логики.

---

## Исправленные баги

### Инфраструктура

#### `docker-compose.dev.yml`
- **Добавлены зависимости от `backend-redis`** для сервисов `backend` и `backend-worker` — ранее воркер мог стартовать без Redis и падал при первой задаче.
- **Добавлен healthcheck для `backend-db`** — сервисы теперь ждут готовности БД через `condition: service_healthy`, а не просто запуска.
- **Добавлены `restart: unless-stopped`** для всех сервисов — автоматический перезапуск при падении.
- **Исправлен мапинг порта БД** — `5433:5432` вместо `5433:5433`, т.к. Postgres внутри контейнера слушает 5432.

#### `.env.dev`
- **Переименована `CELERY_BROKER_URL` → `REDIS_URL`** — `tasks.py` читает именно `REDIS_URL`, переменная не совпадала.
- **Удалён `PGPORT=5433`** — порт внутри контейнера стандартный (5432), нестандартный порт ломал подключение.

#### `frontend/Dockerfile`
- **Удалено копирование `.env.production`** — файл не существует в проекте, Docker build падал с ошибкой `not found`.

#### `frontend/next.config.ts` → `frontend/next.config.mjs`
- **Переименован `next.config.ts` в `next.config.mjs`** — Next.js 14 не поддерживает `.ts` конфиг, сборка падала с ошибкой.

---

### Backend

#### `src/service.py`
- **Инвертирован порядок удаления в `delete_file`** — теперь сначала удаляется запись из БД, потом файл с диска. Раньше если `commit` падал, файл уже был удалён, а запись оставалась.
- **`DB_URL` использует fallback `5432`** для порта — `os.environ.get('PGPORT', '5432')` вместо `os.environ.get('PGPORT')`.

#### `src/models.py`
- **Добавлен `ondelete="CASCADE"` на `Alert.file_id`** — при удалении файла связанные алерты удаляются автоматически. Раньше удаление файла с алертами вызывало `ForeignKeyViolation`.

#### `src/tasks.py`
- **Добавлен `try/except` с логированием во все Celery-таски** — ошибки логируются и пробрасываются для retry, файлы больше не застревают в статусе `processing` навсегда.
- **Добавлены `autoretry_for=(Exception,), max_retries=3, retry_backoff=True`** — автоматический повтор с экспоненциальной задержкой.

#### `migrations/versions/a1b2c3d4e5f6_add_cascade_delete.py`
- **Создана новая миграция** — пересоздаёт FK `alerts_file_id_fkey` с `ON DELETE CASCADE`.

---

### Frontend

#### `src/app/layout.tsx`
- **Исправлен путь favicon** — `/favicon.ico` вместо `/public/favicon.ico`. В Next.js файлы из `public/` доступны по корневому пути, старый путь давал 404.

#### `package.json`
- **Зафиксирована версия `next: "^14.2.0"`** вместо `"latest"` — `latest` тянул Next.js 16, несовместимый с React 18.
- **Добавлены `@types/react` и `@types/react-dom`** — TypeScript-типы для React отсутствовали.

#### `tsconfig.json`
- **Включён `strict: true`** — строгий режим TypeScript.
- **Добавлены `paths` алиасы `@/*`** — подготовка для FSD-структуры (этап 4).

---

## Файлы изменённые на этом этапе

| Файл | Изменение |
|------|-----------|
| `docker-compose.dev.yml` | depends_on, healthcheck, restart, port mapping |
| `.env.dev` | REDIS_URL, удалён PGPORT |
| `frontend/Dockerfile` | убрано копирование .env.production |
| `frontend/next.config.mjs` | заменён next.config.ts (новый файл) |
| `frontend/src/app/layout.tsx` | путь favicon |
| `frontend/package.json` | зафиксирован next, добавлены @types |
| `frontend/tsconfig.json` | strict: true, paths |
| `backend/src/service.py` | порядок удаления, fallback порта |
| `backend/src/models.py` | ondelete CASCADE |
| `backend/src/tasks.py` | try/except, autoretry, logging |
| `backend/migrations/versions/a1b2c3d4e5f6_add_cascade_delete.py` | новая миграция |
