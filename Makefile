VENV_DIR = .venv
PYTHON = python3.14
PIP = $(VENV_DIR)/bin/pip
PYTHON_VENV = $(VENV_DIR)/bin/python
PRE_COMMIT = $(VENV_DIR)/bin/pre-commit


.PHONY: venv format run


venv: .venv/pyvenv.cfg $(PKG_DIR)
	# Create virtual environment.

.venv/pyvenv.cfg: backend/pyproject.toml $(PKG_DIR)
	$(PYTHON) -m venv $(VENV_DIR)
	$(PIP) -q install --upgrade pip wheel pre-commit

format: venv
	# Run checking and formatting sources.
	$(PRE_COMMIT) run -a

run:
	# Run services.
	docker compose -f docker-compose.dev.yml up
