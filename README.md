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

## Решение

Подробный разбор изменений, обоснования решений (ADR) и таблица найденных багов —
в [`SOLUTION.md`](./SOLUTION.md).

**Быстрый старт:**
```bash
docker compose -f docker-compose.dev.yml up -d --build
docker exec -it backend alembic upgrade head
```

**Проверки (без Docker):**
```bash
cd backend && uv sync && uv run pytest -q      # тесты (+ ruff / mypy)
cd frontend && npm ci && npm run build          # сборка фронтенда
```

Удобные цели собраны в `Makefile` (`make up`, `make migrate`, `make backend-test`, …),
а lint/type/test гоняются в CI (`.github/workflows/ci.yml`).

