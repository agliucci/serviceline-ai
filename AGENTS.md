# ServiceLine AI — Agent notes

Temporary product name: **ServiceLine AI**. Branding lives in `apps/api/app/core/branding.py` and `apps/web/src/lib/branding.ts`.

This is a production multi-tenant HVAC AI receptionist SaaS. Do not add mocks to production paths. Demo mode requires `APP_ENV=development|test` and `DEMO_MODE=true`.

## Stack

- FastAPI (`apps/api`) is the privileged API.
- SvelteKit 2 (`apps/web`) is the customer UI.
- Supabase Postgres + Auth; Redis; Dramatiq workers.
- Retell (voice), Cal.com (booking authority), Jobber (CRM sync), Stripe meters, Twilio SMS, Resend email.

## Commands

```bash
make setup
make dev
make lint
make typecheck
make test
make test-e2e
make test-all
```

## Rules

- Never buy phone numbers, hit live Jobber, send real SMS/email, use Stripe live, deploy production, or git push without explicit owner permission.
- Tenant from verified session or Retell call mapping — never from caller-supplied organization IDs.
- Legal pages are templates, not compliance claims.
- Keep `docs/BUILD_STATUS.md` and `docs/ACCEPTANCE_MATRIX.md` current.
- Consult current official provider docs before changing integrations. Pin versions in env and ADRs.

See `docs/ARCHITECTURE.md` and `docs/IMPLEMENTATION_PLAN.md`.
