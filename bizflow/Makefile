.PHONY: install dev-install format lint test test-unit test-integration test-e2e migrate migrate-check seed run worker healthcheck clean docs

# Installation
install:
	pip install -e ".[dev]"

dev-install:
	pip install -e ".[dev]"
	pre-commit install

# Code quality
format:
	ruff format app tests
	black app tests

lint:
	ruff check app tests
	mypy app

lint-fix:
	ruff check --fix app tests

# Testing
test:
	pytest tests/ -v --cov=app --cov-report=term-missing

test-unit:
	pytest tests/unit -v -m unit

test-integration:
	pytest tests/integration -v -m integration

test-e2e:
	pytest tests/e2e -v -m e2e

# Database
migrate:
	alembic revision --autogenerate -m "$(msg)"

migrate-up:
	alembic upgrade head

migrate-down:
	alembic downgrade -1

migrate-check:
	alembic check

seed:
	python scripts/seed.py

# Application
run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run-prod:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

worker:
	celery -A app.infrastructure.messaging worker --loglevel=info

worker-beat:
	celery -A app.infrastructure.messaging beat --loglevel=info

healthcheck:
	python scripts/healthcheck.py

# Cleanup
clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +

# Documentation
docs-serve:
	cd docs && python -m http.server 8080