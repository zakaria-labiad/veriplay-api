.PHONY: install run lint format test migrate makemigration seed reset clear validate check-env

PYTHON ?= $(subst \,/,$(LOCALAPPDATA))/Programs/Python/Python312/python.exe

STABLE_LINT_TARGETS = \
	src/app \
	scripts \
	tests

message ?= migration

install:
	poetry env use "$(PYTHON)"
	poetry install --no-root --extras dev

check-env:
	@if exist .env (exit /b 0) else if exist ..\.env (exit /b 0) else (echo Missing environment file. Copy ..\.env.example to ..\.env or create veriplay-mvp-api\.env before running database/server targets. && exit /b 1)

run: check-env
	poetry run uvicorn app.main:app --app-dir src --host 0.0.0.0 --port 8000 --reload

lint:
	poetry run ruff check $(STABLE_LINT_TARGETS)

format:
	poetry run ruff format $(STABLE_LINT_TARGETS)

test:
	poetry run pytest -vv

migrate: check-env
	poetry run python scripts/migrate.py

makemigration: check-env
	poetry run alembic -c migrations/alembic.ini revision --autogenerate -m "$(message)"

seed: check-env
	poetry run python scripts/seed.py

reset: check-env  ## drop DB, re-create tables, seed data
	poetry run python scripts/reset_db.py
	poetry run python scripts/seed.py

clear:
	poetry run python scripts/clear_artifacts.py

validate: lint test
