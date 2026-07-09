# Convenience targets for local development.
.DEFAULT_GOAL := help

PY := uv run
COMPOSE := docker compose -f docker-compose.dev.yml

.PHONY: help up down restart migrate logs ps verify backend-test backend-lint backend-typecheck backend-format frontend-build frontend-test frontend-dev clean

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

up: ## Build & start the dev stack
	$(COMPOSE) up -d --build

down: ## Stop & remove containers (keeps the DB volume)
	$(COMPOSE) down

restart: ## Restart all services
	$(COMPOSE) restart

migrate: ## Apply Alembic migrations
	docker exec backend alembic upgrade head

logs: ## Tail service logs
	$(COMPOSE) logs -f

ps: ## Show container status
	$(COMPOSE) ps

backend-test: ## Run backend tests
	cd backend && $(PY) pytest -q

backend-lint: ## Ruff lint + format check
	cd backend && $(PY) ruff check . && $(PY) ruff format --check .

backend-typecheck: ## Mypy
	cd backend && $(PY) mypy src

backend-format: ## Apply ruff fixes + formatting
	cd backend && $(PY) ruff check --fix . && $(PY) ruff format .

verify: backend-lint backend-typecheck backend-test ## Backend: lint + typecheck + tests

frontend-build: ## Build the frontend (type-checks)
	cd frontend && npm run build

frontend-test: ## Run frontend unit tests
	cd frontend && npm test

frontend-dev: ## Run the frontend dev server
	cd frontend && npm run dev

clean: ## Remove all containers, networks and the DB volume
	$(COMPOSE) down -v
