# ServiceLine AI

Multi-tenant AI phone receptionist SaaS for United States HVAC service companies.

**ServiceLine AI** is a temporary, replaceable product name. Change `PUBLIC_PRODUCT_NAME` / `PRODUCT_SLUG` rather than editing copy across the repo.

This is not an MVP. See `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md`, and `docs/ACCEPTANCE_MATRIX.md`.

Legal, privacy, TCPA, PCI, and SOC 2 language in the product is **template copy for counsel review**, not a claim of compliance.

## Requirements

- Docker Desktop
- Python 3.12 (repo pins `>=3.12,<3.14`; uv manages the API venv)
- Node.js 22 (Active LTS) and pnpm
- Optional: [Supabase CLI](https://supabase.com/docs/guides/cli) for full Auth locally

## Commands

```bash
make setup      # install deps, start Docker deps, migrate, seed demo (dev only)
make dev        # API + worker + web
make lint
make typecheck
make test
make test-e2e
make test-all
```

Copy `.env.example` to `.env` and fill secrets. Never commit `.env`.

## Local services (docker compose)

- Postgres 16 on `5432`
- Redis 7 on `6379`
- Mailpit on `8025` (SMTP `1025`) — captured email

## What not to do without explicit permission

Do not purchase phone numbers, enable A2P/SMS add-ons, use Stripe live mode, mutate a live Jobber account, deploy production, send real messages, or push to a remote git host.

## Pioneer Heating & Cooling

Fictional demo tenant for local development. Seed refuses to run in production.
