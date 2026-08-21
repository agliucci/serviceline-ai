.PHONY: setup dev lint typecheck test test-e2e test-all migrate seed fmt worker web api down tunnel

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
	@# pnpm 10+ blocks dependency build scripts until approved (esbuild needs this for Vite)
	cd apps/web && $(PNPM) approve-builds --all >/dev/null 2>&1 || true
	cd apps/web && $(PNPM) exec svelte-kit sync
	$(MAKE) migrate
	$(MAKE) seed
	@echo "Setup complete. Run make dev"

dev:
	$(COMPOSE) up -d postgres redis mailpit
	@echo "Starting API, worker, and web. Mailpit UI: http://localhost:8025"
	$(MAKE) -j3 api worker web

# Stale shell placeholders (e.g. localhost:54321) must not override root .env
CLEAR_SUPABASE_ENV := env -u SUPABASE_URL -u SUPABASE_ANON_KEY -u SUPABASE_SERVICE_ROLE_KEY -u SUPABASE_JWT_SECRET -u SUPABASE_AUTH_EXTERNAL_URL -u PUBLIC_SUPABASE_URL -u PUBLIC_SUPABASE_ANON_KEY

api:
	cd apps/api && $(CLEAR_SUPABASE_ENV) $(UV) run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Stable public HTTPS for Retell. Requires: ngrok auth + NGROK_DOMAIN in .env
tunnel:
	@domain=$$(grep -E '^NGROK_DOMAIN=' .env 2>/dev/null | cut -d= -f2- | tr -d '"' | tr -d "'" ); \
	if [ -z "$$domain" ]; then echo "Set NGROK_DOMAIN in .env (e.g. yourname.ngrok-free.app)"; exit 1; fi; \
	echo "Tunneling http://127.0.0.1:8000 -> https://$$domain"; \
	ngrok http 8000 --url=$$domain

worker:
	cd apps/api && $(CLEAR_SUPABASE_ENV) $(UV) run dramatiq app.tasks.broker --processes 1 --threads 4

web:
	cd apps/web && $(CLEAR_SUPABASE_ENV) $(PNPM) dev --host --port 5173

migrate:
	cd apps/api && $(CLEAR_SUPABASE_ENV) $(UV) run alembic upgrade head

seed:
	cd apps/api && $(CLEAR_SUPABASE_ENV) $(UV) run python -m app.db.seed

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
