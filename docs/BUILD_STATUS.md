# ServiceLine AI — Build Status

**Updated:** 21 August 2026

## Recent

- Hardening: sync emergency rules + transfer destinations from onboarding; Stripe Billing Meter created (test) + `stripe.submit_meter` outbox; team invites email when Resend is configured.
- Fixed service-area gap: onboarding ZIPs were saved only in wizard JSON; voice `check_service_area` reads `service_area_rules`. Sync on step 5 + activate; staging Test HVAC backfilled (491 MA ZIPs, `01085` covered).
- Onboarding **Activate** now auto-provisions a Retell voice agent by cloning `RETELL_TEMPLATE_AGENT_ID` (no number purchase). Optional existing number from the phone step is saved as `pending`.
- Railway staging: Jobber connected for Test HVAC; Retell agent/phone manually linked for smoke tests; template agent id set on api/worker.
- Jobber OAuth connected for Agliucci9 HVAC (account **Test**).
- After confirmed Cal.com booking: outbox topic `jobber.sync_appointment` → find/create Jobber client → `requestCreate` with assessment schedule.
- Live smoke sync + phone booking (Ronaldo Messi) synced to Jobber.
- Stripe **test** Checkout + Portal + webhooks live; Agliucci9 billing_accounts status **active** (`cus_V7CaqKcEcEP3tz` / `sub_1U6yBnQpHmQ2mZiOkgiYwXt5`). Period read from subscription items (API 2025-10-29.clover).
- Meter usage submit still deferred.

## Commands executed

- Created repo at `~/Projects/serviceline-ai`; moved agent workspace there.
- Consulted Retell (OpenAPI 2026-08-12), Jobber (GraphQL `2025-04-16`), Cal.com v2 (`cal-api-version: 2024-09-04`), Stripe Billing Meters (`2025-10-29.clover`), SvelteKit 2.70.x, FastAPI 0.141.x.
- Installed uv 0.12.5; pinned Python 3.12.
- Docker Compose: Postgres 16 on host **55432** (local 5432 already occupied), Redis 7, Mailpit.
- `uv sync --all-extras` in `apps/api`.
- `uv run alembic upgrade head` — PASS
- `uv run ruff check app tests` — PASS
- `uv run pytest -q` — **16 passed**, coverage **68.36%** (threshold 55%)

## Implemented in this repository

- Planning docs, ADRs, threat model, provider setup, Railway/runbooks, operations/launch checklist.
- Full SQL schema, RLS, Alembic.
- FastAPI: health, tenancy (last-owner protection), dashboard reads, Retell tools, inbound/lifecycle webhooks, booking integrity (Redis lock + hold + idempotency), Cal.com adapter + test fixture, Jobber OAuth/PKCE + HMAC, encryption, redaction.
- SvelteKit 2 public site and dashboard routes; branding centralized.
- 40 Retell simulation case definitions + `scripts/retell_simulations.py`.
- GitHub Actions CI (no auto production deploy).

## Tests

| Suite | Result |
| --- | --- |
| API pytest (16 tests) | PASS 18 Aug 2026 |
| Frontend Vitest / Playwright | Not executed this session (install pending) |
| Retell live batch simulations | BLOCKED_EXTERNAL (`RETELL_API_KEY`, usage charges) |
| Load tests | Not executed |

## Blocked on owner

Supabase project, Retell account, Stripe test/live, Cal.com, Jobber developer app, Twilio + A2P, Resend, Railway, DNS/TLS, counsel review, explicit permission to buy numbers / deploy production / `git push`. Details: `docs/ACCEPTANCE_MATRIX.md` section H.
