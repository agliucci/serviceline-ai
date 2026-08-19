.PHONY: setup dev lint typecheck test test-e2e test-all migrate seed fmt worker web api down

UV ?= uv
PNPM ?= pnpm
COMPOSE ?= docker compose
export PATH := $(HOME)/.local/bin:$(PATH)

setup:
	@test -f .env || cp .env.example .env
	$(COMPOSE) up -d postgres redis mailpit
	@echo "Waiting for Postgres..."
	@until $(COMPOSE) exec -T postgres pg_isready -U serviceline >/dev/null 2>&1; do sleep 1; done
	cd apps/api && $(UV) sync --all-extras
	cd apps/web && $(PNPM) install
	$(MAKE) migrate
	$(MAKE) seed
	@echo "Setup complete. Run make dev"

dev:
	$(COMPOSE) up -d postgres redis mailpit
	@echo "Starting API, worker, and web. Mailpit UI: http://localhost:8025"
	$(MAKE) -j3 api worker web

api:
	cd apps/api && $(UV) run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

worker:
	cd apps/api && $(UV) run dramatiq app.tasks.broker --processes 1 --threads 4

web:
	cd apps/web && $(PNPM) dev --host --port 5173

migrate:
	cd apps/api && $(UV) run alembic upgrade head

seed:
	cd apps/api && $(UV) run python -m app.db.seed

lint:
	cd apps/api && $(UV) run ruff check app tests
	cd apps/api && $(UV) run ruff format --check app tests
	cd apps/web && $(PNPM) lint

fmt:
	cd apps/api && $(UV) run ruff check --fix app tests
	cd apps/api && $(UV) run ruff format app tests
	cd apps/web && $(PNPM) format

typecheck:
	cd apps/api && $(UV) run basedpyright
	cd apps/web && $(PNPM) check

test:
	cd apps/api && $(UV) run pytest -q
	cd apps/web && $(PNPM) test

test-e2e:
	cd apps/web && $(PNPM) test:e2e
	cd tests/e2e && $(PNPM) exec playwright test || npx playwright test

test-all: lint typecheck test test-e2e
	cd tests/load && echo "Load tests: see tests/load/README.md"
	cd tests/security && echo "Security tests included in API pytest"

down:
	$(COMPOSE) down

rotate-key:
	cd apps/api && $(UV) run python -m app.core.crypto rotate
