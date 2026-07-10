## Тестовое задание на позицию Fullstack разработчика (Python + React)

**Вводные:**
1. Здесь представлен MVP проект файлообменника. Он позволяет загружать файлы, проверяет их на подозрительный контент и отправляет алерты;
2. Репозиторий содержит в себе бэкенд и фронтенд части;
3. В обоих частях присутствуют баги, неоптимизированный код, неудачные архитектурные решения.

**Задачи:**
1. Проведите рефакторинг бэкенда, не ломая бизнес-логики: предложите свое видение архитектуры и реализуйте его;
2. (Дополнительно) На бэкенде есть возможность неочевидной оптимизации - выполните ее;
3. (Дополнительно) Разбейте логику фронтенда на слои;

**Запуск:**
1. ```docker compose -f docker-compose.dev.yml up```
2. ```docker exec -it backend alembic upgrade head```


**Открыть фронт:** ```http://localhost:3000/test``` 

**Открыть бэк:** ```http://localhost:8000/docs```

---

### 1. Архитектура бэкенда

Было: вся логика в двух файлах (`app.py` — роуты, `service.py` — бизнес-логика и работа с БД вперемешку), сессии БД открывались вручную в каждой функции, `service.py` и `tasks.py` создавали два независимых `create_async_engine` на одну и ту же БД.

Стало — три тонких слоя:
```
backend/src/
  main.py                 # FastAPI(), CORS, include_router(...)
  core/config.py          # переменные окружения, пороги проверки файлов
  core/db.py               # единственный engine/session_maker, Depends(get_session)
  api/routes/              # files.py, alerts.py — только HTTP-слой
  services/                # file_service.py, scan_service.py, metadata_service.py, alert_service.py
  repositories/            # files_repo.py, alerts_repo.py — только SQL, без бизнес-правил
```
Роуты получают сессию БД через `Depends(get_session)` вместо ручного открытия сессии в каждой функции; `main.py` и `tasks.py` используют один и тот же `core/db.py`.

### 2. Неочевидная оптимизация — Celery

Было: обработка файла шла цепочкой из **3 отдельных Celery-тасок** (`scan_file_for_threats` → `extract_file_metadata` → `send_file_alert`), каждая ставила следующую через `.delay()`. Это 3 захода в брокер (Redis) и 3 отдельные сессии БД на один файл.

Стало: одна таска `process_file_task` в `tasks.py`, один `async with async_session_maker()`, все три шага (скан → метаданные → алерт) выполняются последовательно в процессе воркера. Round-trip'ы через брокер сокращены с 3 до 1, открытий сессии БД — с 3 до 1. Логика каждого шага вынесена в чистые функции (`services/scan_service.py`, `services/metadata_service.py`, `services/alert_service.py`), которые тоже переиспользуются.

### 3. Слои фронтенда

Было: весь UI, состояние, fetch-запросы и форматирование в одном файле `page.tsx`

Стало:
```
frontend/src/
  lib/api/                 # client.ts, files.ts, alerts.ts — типизированные fetch-обёртки
  lib/format.ts             # formatDate, formatSize, getLevelVariant, getProcessingVariant
  types/                     # file.ts, alert.ts
  hooks/                     # useFileDashboard.ts, useUploadFile.ts — состояние и загрузка данных
  components/                # FilesTable.tsx, AlertsTable.tsx, UploadModal.tsx
  app/page.tsx                # тонкая композиция хуков и компонентов (~80 строк)
```
Базовый URL API вынесен в `NEXT_PUBLIC_API_URL` (с фоллбеком на прежний `http://localhost:8000`, если переменная не задана).

### 4. Исправление бага DELETE /files/{id}

Было: удаление файла падало с 500 (`ForeignKeyViolationError`), если у него уже были алерты — в модели `alerts.file_id` не было `ON DELETE CASCADE`, а `delete_file` не удаляла связанные алерты. Баг воспроизводился и в исходном коде один в один.

Исправлено на уровне БД: `ForeignKey("files.id", ondelete="CASCADE")` в `models.py` + новая миграция `249bb9e37c00_alerts_file_id_cascade_delete.py` (пересоздаёт constraint `alerts_file_id_fkey` с `ON DELETE CASCADE`). При удалении файла связанные алерты удаляются автоматически на уровне Postgres, код `delete_file` не менялся. Проверено: `DELETE /files/{id}` → `204`, повторный `GET` → `404`, алерты файла пропадают из `GET /alerts`.

### 5. Исправление сборки frontend (`.env.production`)

Было: `frontend/Dockerfile` копирует `.env.production` (`COPY --from=builder /app/.env.production ./.env.production`), которого не было в репозитории — `docker compose up --build` падал на сборке фронтенда ещё до всех остальных изменений, независимо от рефакторинга.

Исправлено: добавлен пустой `frontend/.env.production`, чтобы шаг `COPY` в Dockerfile не падал. На поведение приложения не влияет — `NEXT_PUBLIC_API_URL` по-прежнему берётся из окружения с фоллбеком на `http://localhost:8000`.

**Оговорка:** коммитить `.env*`-файлы в репозиторий в общем случае не лучшая практика (в проекте уже был такой прецедент — `.env.dev` в корне); здесь файл пустой и секретов не содержит, добавлен только чтобы не падал `COPY` в Dockerfile. Более правильный вариант для реального проекта — не коммитить файл вовсе, а создавать его на лету в builder-стадии Dockerfile (`RUN touch .env.production` перед `next build`) или прокидывать переменные через build-args/CI secrets.