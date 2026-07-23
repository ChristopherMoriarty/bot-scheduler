# Colors
GREEN=\033[0;32m
BLUE=\033[0;34m
YELLOW=\033[0;33m
RED=\033[0;31m
CYAN=\033[0;36m
NC=\033[0m

export TERM=xterm-256color

ALEMBIC_DIR=app/database/migrations

.PHONY: setup-local install run env pre-commit-install test lint format type-check migrate upgrade downgrade docker-up docker-down docker-logs help

setup-local: install pre-commit-install env
	@mkdir -p data
	@echo "$(GREEN)Local setup completed successfully!$(NC)"

install:
	@echo "$(BLUE)Installing dependencies...$(NC)"
	poetry install
	@echo "$(GREEN)Dependencies installed successfully!$(NC)"

pre-commit-install:
	@echo "$(BLUE)Installing pre-commit hooks...$(NC)"
	poetry run pre-commit install --install-hooks
	@echo "$(GREEN)Pre-commit hooks installed successfully!$(NC)"

env:
	@if [ ! -f .env ]; then \
		if [ -f .env-example ]; then \
			echo "$(BLUE)Creating .env file from .env-example...$(NC)"; \
			cp .env-example .env; \
			echo "$(GREEN)  .env file created successfully$(NC)"; \
			echo "$(YELLOW)  Please update .env file with your actual values$(NC)"; \
		else \
			echo "$(RED)Error: .env-example file not found$(NC)"; \
			exit 1; \
		fi; \
	else \
		echo "$(CYAN).env file already exists$(NC)"; \
	fi

run:
	@echo "$(BLUE)Starting bot...$(NC)"
	poetry run python -m app.main

docker-up:
	@mkdir -p data
	@echo "$(BLUE)Starting Docker containers...$(NC)"
	docker compose up -d --build
	@echo "$(GREEN)Docker containers started successfully!$(NC)"

docker-down:
	@echo "$(BLUE)Stopping Docker containers...$(NC)"
	docker compose down
	@echo "$(GREEN)Docker containers stopped successfully!$(NC)"

docker-logs:
	@echo "$(BLUE)Showing Docker logs...$(NC)"
	docker compose logs -f bot

test:
	@echo "$(BLUE)Running tests...$(NC)"
	poetry run pytest -q

lint:
	@echo "$(BLUE)Running ruff linter...$(NC)"
	poetry run ruff check app/ tests/

format:
	@echo "$(BLUE)Formatting code with ruff...$(NC)"
	poetry run ruff format app/ tests/
	poetry run ruff check --fix app/ tests/

type-check:
	@echo "$(BLUE)Running type checker (mypy)...$(NC)"
	poetry run mypy app/ --config-file=mypy.ini

migrate:
	@if [ -z "$(name)" ]; then \
		echo "$(RED)Usage: make migrate name=\"your migration message\"$(NC)"; \
		echo "$(YELLOW)Example: make migrate name=\"add users table\"$(NC)"; \
		exit 1; \
	fi
	@echo "$(BLUE)Generating Alembic revision...$(NC)"
	poetry run alembic -c $(ALEMBIC_DIR)/alembic.ini revision --autogenerate -m "$(name)"
	@echo "$(GREEN)Migration created. Don't forget to commit changes.$(NC)"

upgrade:
	@echo "$(BLUE)Running Alembic upgrade to head...$(NC)"
	@mkdir -p data
	poetry run alembic -c $(ALEMBIC_DIR)/alembic.ini upgrade head
	@echo "$(GREEN)Database upgraded successfully!$(NC)"

downgrade:
	@echo "$(BLUE)Running Alembic downgrade (one step)...$(NC)"
	poetry run alembic -c $(ALEMBIC_DIR)/alembic.ini downgrade -1
	@echo "$(GREEN)Database downgraded one step.$(NC)"

help:
	@echo "$(CYAN)Available targets:$(NC)"
	@echo "  setup-local         Install deps, hooks, create .env"
	@echo "  install             Install poetry dependencies"
	@echo "  env                 Create .env from .env-example"
	@echo "  run                 Start the telegram bot locally"
	@echo "  docker-up           Build and start bot in Docker"
	@echo "  docker-down         Stop Docker containers"
	@echo "  docker-logs         Follow bot container logs"
	@echo "  test                Run pytest"
	@echo "  lint                Run ruff check"
	@echo "  format              Format code with ruff"
	@echo "  type-check          Run mypy"
	@echo "  migrate name=\"...\"  Create alembic revision"
	@echo "  upgrade             Apply migrations"
	@echo "  downgrade           Rollback one migration"
