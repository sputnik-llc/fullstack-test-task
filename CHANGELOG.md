# Changelog

Список заметных изменений. Исходное задание оставлено как есть, этот лог описывает рефакторинг поверх него.

## [Unreleased] — рефакторинг

### Бэкенд
- Монолит (`app/models/schemas/service/tasks`) разбит на слои: `core`, `db`, `repositories`, `services`, `storage`, `schemas`, `tasks`, `api`.
- Конфиг в одном `Settings` (`pydantic-settings`); сессии приходят через Depends; репозитории владеют SQL, сервисы — транзакциями.
- Доменные исключения маппятся в HTTP на границе API; добавлены `/health`, middleware с `X-Request-ID`, логирование и graceful shutdown.
- Оптимизация: три Celery-задачи сканирования (скан / метаданные / алерт) схлопнуты в одну транзакционную задачу; убран глобальный event-loop в воркере (`asyncio.run` + `NullPool`).
- Аплоад стримится на диск с лимитом размера вместо буферизациии всего файла в памяти.
- Добавлена runtime-зависимость `greenlet` (нужна async-SQLAlchemy).
- Миграции: индексы для `created_at` и `alerts.file_id`; `ON DELETE CASCADE` для `alerts.file_id`.
- Багфикс: `DELETE /files/{id}` больше не возвращает 500 для отсканированных файлов.

### Фронтенд
- Один компонент разбит на `shared` (api/lib) и `features/{files,alerts}` (api/types/hooks/components); `app/page.tsx` стал тонкой композицией.
- Базовый URL через `NEXT_PUBLIC_API_URL`; централизованный `apiFetch` с типизированными ошибками.
- Polling, пока файлы в обработке; удаление (с подтверждением) и переименование; метаданные в таблице.
- Починен favicon (конвенция `app/icon.ico`, учитывает basePath).

### Инфраструктура
- Починена сборка образа фронта (убран `COPY` несуществующего файла).
- Добавлены healthchecks для Postgres/Redis, restart-политики и корректные `depends_on`.
- Маунт Postgres перенесён на `/var/lib/postgresql` (требование `postgres:18+`).
- Добавлены CI (GitHub Actions), `Makefile` и pre-commit.

### Тесты
- pytest (24 теста): scan_rules, storage, scan_service, files API, health — на изолированной SQLite.
- Vitest для хуков `useFiles`/`useAlerts` во фронтенде.
