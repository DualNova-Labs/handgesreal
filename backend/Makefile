# Gesture Talk Backend Makefile
# Common commands for development and deployment

.PHONY: help install dev prod test lint format clean migrate seed docker-up docker-down

# Default target
help:
	@echo "Gesture Talk Backend - Available Commands"
	@echo "=========================================="
	@echo ""
	@echo "Development:"
	@echo "  make install     - Install dependencies"
	@echo "  make dev         - Start development server"
	@echo "  make prod        - Start production server"
	@echo "  make test        - Run tests"
	@echo "  make lint        - Run linters"
	@echo "  make format      - Format code"
	@echo ""
	@echo "Database:"
	@echo "  make migrate     - Run database migrations"
	@echo "  make migration   - Create new migration (use MSG='description')"
	@echo "  make seed        - Seed database with initial data"
	@echo "  make db-reset    - Reset database (WARNING: deletes all data)"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-up   - Start all services with Docker Compose"
	@echo "  make docker-down - Stop all Docker services"
	@echo "  make docker-logs - View Docker logs"
	@echo "  make docker-build - Build Docker images"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean       - Remove cache and temporary files"
	@echo "  make setup       - Full setup (install, migrate, seed)"
	@echo "  make secret      - Generate a new secret key"
	@echo ""

# Variables
PYTHON = python
PIP = pip
UVICORN = uvicorn
ALEMBIC = alembic
PYTEST = pytest
BLACK = black
ISORT = isort
FLAKE8 = flake8
MYPY = mypy

# Install dependencies
install:
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

# Install development dependencies
install-dev: install
	$(PIP) install black isort flake8 mypy pytest pytest-asyncio pytest-cov

# Start development server
dev:
	$(UVICORN) main:app --host 0.0.0.0 --port 8000 --reload --reload-dir app

# Start production server
prod:
	$(UVICORN) main:app --host 0.0.0.0 --port 8000 --workers 4

# Run tests
test:
	$(PYTEST) tests/ -v --tb=short

# Run tests with coverage
test-cov:
	$(PYTEST) tests/ -v --cov=app --cov-report=html --cov-report=term-missing

# Lint code
lint:
	$(FLAKE8) app/ --max-line-length=100 --ignore=E501,W503
	$(MYPY) app/ --ignore-missing-imports

# Format code
format:
	$(BLACK) app/ --line-length=100
	$(ISORT) app/ --profile=black

# Check formatting without making changes
format-check:
	$(BLACK) app/ --check --line-length=100
	$(ISORT) app/ --check-only --profile=black

# Run database migrations
migrate:
	$(ALEMBIC) upgrade head

# Create a new migration
migration:
ifndef MSG
	$(error MSG is required. Usage: make migration MSG='description')
endif
	$(ALEMBIC) revision --autogenerate -m "$(MSG)"

# Rollback last migration
migrate-rollback:
	$(ALEMBIC) downgrade -1

# Show migration history
migrate-history:
	$(ALEMBIC) history --verbose

# Show current migration
migrate-current:
	$(ALEMBIC) current

# Seed database with initial data
seed:
	$(PYTHON) -c "import asyncio; from app.core.database import init_db, create_tables; asyncio.run(create_tables()); asyncio.run(init_db())"

# Reset database (WARNING: deletes all data)
db-reset:
	@echo "WARNING: This will delete all data in the database!"
	@read -p "Are you sure? [y/N] " confirm && [ "$$confirm" = "y" ]
	$(ALEMBIC) downgrade base
	$(ALEMBIC) upgrade head
	@echo "Database reset complete."

# Docker commands
docker-up:
	docker-compose up -d

docker-up-dev:
	docker-compose --profile dev up -d

docker-down:
	docker-compose down

docker-down-volumes:
	docker-compose down -v

docker-logs:
	docker-compose logs -f

docker-logs-backend:
	docker-compose logs -f backend

docker-build:
	docker-compose build

docker-rebuild:
	docker-compose build --no-cache

docker-shell:
	docker-compose exec backend /bin/bash

docker-db:
	docker-compose exec db psql -U gesture_talk -d gesture_talk_db

# Clean up cache and temporary files
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	@echo "Cleaned up cache and temporary files."

# Full setup
setup: install migrate seed
	@echo ""
	@echo "Setup complete! Run 'make dev' to start the development server."

# Generate a new secret key
secret:
	@$(PYTHON) -c "import secrets; print('Generated SECRET_KEY:', secrets.token_urlsafe(32))"

# Check if all required tools are installed
check-tools:
	@echo "Checking required tools..."
	@which $(PYTHON) > /dev/null || (echo "Python not found" && exit 1)
	@which $(PIP) > /dev/null || (echo "pip not found" && exit 1)
	@echo "All required tools are installed."

# Show environment info
info:
	@echo "Python: $$($(PYTHON) --version)"
	@echo "pip: $$($(PIP) --version)"
	@echo "Working directory: $$(pwd)"
	@echo ""
	@echo "Environment variables:"
	@echo "  DATABASE_URL: $${DATABASE_URL:-sqlite+aiosqlite:///./gesture_talk.db}"
	@echo "  DEBUG: $${DEBUG:-true}"
	@echo "  HOST: $${HOST:-0.0.0.0}"
	@echo "  PORT: $${PORT:-8000}"

# Health check
health:
	@curl -s http://localhost:8000/health | python -m json.tool || echo "Server not running"

# API docs
docs:
	@echo "Opening API documentation..."
	@$(PYTHON) -c "import webbrowser; webbrowser.open('http://localhost:8000/api/docs')" || echo "Visit http://localhost:8000/api/docs"
