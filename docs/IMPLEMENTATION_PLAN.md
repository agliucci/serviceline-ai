# ServiceLine AI — Implementation Plan

**Product:** ServiceLine AI (temporary, replaceable brand)  
**Market:** United States HVAC service companies  
**Reference date:** 18 August 2026  
**Status:** Executing. Plan is the source of truth for sequencing; `docs/BUILD_STATUS.md` is the live progress log.

This is a production multi-tenant SaaS, not an MVP. Work proceeds in complete vertical slices. A slice is not done until formatting, linting, type checking, and the slice’s tests pass.

---

## 1. Documentation sources (consulted 18 August 2026)

| Provider | Official docs used | Pinned / selected version |
| --- | --- | --- |
| Retell AI | https://docs.retellai.com — inbound webhook, secure webhook, function calling, conversation flow, knowledge bases, phone numbers, SMS, simulation/batch test APIs. OpenAPI spec revision `2026-08-12-9e090f0`. | Python package `retell-sdk`. Conversation-flow response engine. Webhook HMAC `X-Retell-Signature` (`v={timestamp},d={hex}`) over raw body. |
| Jobber | https://developer.getjobber.com — OAuth 2.0, GraphQL, versioning, webhooks, changelog. | GraphQL version header `X-JOBBER-GRAPHQL-VERSION: 2025-04-16` (latest active version listed in the official changelog on this date). |
| Cal.com | https://cal.com/docs/api-reference/v2 — slots, reservations, bookings. | Header `cal-api-version: 2024-09-04` for slots/reservations. Booking API v2. |
| Stripe | https://docs.stripe.com — Billing Meters, Checkout, Customer Portal, webhooks. | Stripe API `2025-10-29.clover` via current `stripe` Python SDK. **Do not** use deprecated `subscriptionItems.createUsageRecord`. |
| Supabase | https://supabase.com/docs — Auth, Postgres, RLS, local CLI. | Hosted Postgres + Auth. Service role never shipped to the browser. |
| FastAPI | https://fastapi.tiangolo.com | FastAPI `0.141.x`, Pydantic v2, SQLAlchemy 2 async. |
| SvelteKit | https://svelte.dev/docs/kit | Stable `@sveltejs/kit` 2.x (2.70.x line). SvelteKit 3 is preview-only as of August 2026 and is **not** used. |
| Railway | https://docs.railway.com | Dockerized API, web, worker, Redis. Manual production deploy. |
| Resend | https://resend.com/docs | Transactional email adapter. |
| Twilio | https://www.twilio.com/docs/sms | Transactional SMS adapter (see ADR-0003). |

---

## 2. Runtime and dependency inventory

### 2.1 Local toolchain observed 18 August 2026

| Tool | Observed |
| --- | --- |
| macOS | darwin 25.5.0 |
| Python | 3.14.3 system default; **3.12 also installed** at `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12` |
| Node.js | 22.13.1 (Active LTS) |
| pnpm | 11.22.0 |
| Git | 2.50.1 |
| Docker | 28.3.3 |
| uv | 0.12.5 (installed for this repo) |
| supabase CLI | not installed (documented install step) |
| redis-cli | not installed (Redis runs in Docker) |

**Python pin:** `>=3.12,<3.14`. Python 3.14 is too new to treat as the production runtime until every selected library documents support. Docker images use `python:3.12-slim`.

**Node pin:** `22.x` Active LTS.

### 2.2 Application packages (lockfiles committed)

Backend (uv / `apps/api`): FastAPI, Uvicorn, Pydantic v2 + settings, SQLAlchemy 2 async + asyncpg, Alembic, Redis, Dramatiq + Redis broker + periodiq, httpx, cryptography, structlog, sentry-sdk, stripe, retell-sdk, resend, twilio, pytest, pytest-asyncio, ruff, basedpyright, testcontainers or docker-backed fixtures.

Frontend (pnpm / `apps/web`): SvelteKit 2, Svelte 5, TypeScript strict, Tailwind CSS 4 (`@tailwindcss/vite`), Zod, `@supabase/ssr` + `@supabase/supabase-js`, Vitest, Playwright, eslint, prettier, svelte-check.

### 2.3 External accounts (owner must create; not created by this repo)

| Account | Purpose | Charge risk |
| --- | --- | --- |
| Supabase project | Auth + Postgres | Hosted plan after free tier |
| Retell AI | Voice agents, numbers, simulations | Per-minute voice, number rental, SMS add-on, simulation usage |
| Stripe (test then live) | Subscriptions + meters | Live mode charges customers |
| Cal.com | Booking authority | Plan-dependent |
| Jobber developer app | OAuth + GraphQL + webhooks | Jobber customer plans; marketplace review if public listing |
| Resend | Transactional email | After free quota |
| Twilio (US A2P 10DLC) | Transactional SMS | A2P fees, per-message, number rental |
| Railway | Staging/production compute + Redis | Always billed when deployed |
| Sentry (optional) | Errors/tracing | After free quota |
| GitHub | CI | Minutes |
| Domain + DNS + TLS | Public hostnames | Registrar |

### 2.4 Actions that incur charges or mutate live accounts

**This repository must never perform these without explicit owner permission:**

1. Purchase or import a phone number (Retell or Twilio).
2. Enable Retell SMS add-on / submit A2P brand or campaign (`$4`/`$45` brand, `$15` campaign, `$20/month` per number plus per-SMS — Retell docs 18 Aug 2026).
3. Create Stripe live-mode products, prices, customers, or Checkout sessions.
4. Send real SMS or email to real people.
5. Call Jobber mutations against a live company account.
6. Deploy to Railway production or attach a paid Railway plugin.
7. Push to a remote git host (until asked).
8. Register production OAuth redirect URIs that point at a live domain (staging URIs are owner-configured).

Safe by default: Stripe **test** mode, provider HTTP fixtures, Mailpit local capture, demo seed gated by `APP_ENV=development` + `ALLOW_DEMO_SEED=true`.

---

## 3. Architecture decisions (summary)

Full ADRs live in `docs/adr/`.

| ID | Decision |
| --- | --- |
| ADR-0001 | Dramatiq + Redis + periodiq instead of Celery. Safer ack-after-completion defaults, first-class retries/DLQ/time limits, lower Railway ops surface. Periodiq covers hold expiry, retention, usage reconciliation. |
| ADR-0002 | Cal.com is the exclusive-slot **booking authority**. Jobber has `visitCreate` / `clientCreate` / `requestCreate` / `jobCreate` but **no documented hold + availability + idempotent booking protocol**. Jobber is CRM sync after a confirmed booking. |
| ADR-0003 | Twilio is the transactional SMS adapter. Retell SMS is in-call / two-way chat (`createSMSChat` starts an agent chat, not a template). Custom confirmation copy requires A2P on the sending number. |
| ADR-0004 | Conversation-flow Retell engine (not custom LLM). Custom tools POST to FastAPI. |
| ADR-0005 | SvelteKit 2 (stable), not SvelteKit 3 preview. |
| ADR-0006 | FastAPI is the only privileged data plane. SvelteKit uses cookie session + API. No service-role key in the browser. |
| ADR-0007 | Branding is centralized (`config/branding` + `PUBLIC_PRODUCT_NAME`). |

---

## 4. Phase plan

Each phase ends with: `make lint && make typecheck && make test` (plus e2e when UI exists), local commit if git is available, and `docs/BUILD_STATUS.md` update.

### Phase 0 — Repository foundation

Monorepo layout, Makefile, docker-compose (Postgres, Redis, Mailpit), `.env.example`, license, AGENTS.md, Cursor rules, GitHub Actions skeleton, Dockerfiles, branding config.

### Phase 1 — Database, RLS, encryption

All required tables, FKs, checks, tenant indexes, RLS default-deny, Alembic + equivalent Supabase SQL, credential encryption (AES-GCM, versioned data key), key-rotation CLI, demo seed that **refuses** production.

### Phase 2 — API core

Settings validation, structured JSON logs with redaction, correlation IDs, health/ready, DI, auth from verified JWT, membership/role enforcement, org switching, invitations, last-owner protection, audit log, rate limits, idempotency keys.

### Phase 3 — Onboarding domain

Resumable wizard state machine: incomplete → test → paused → active → degraded → suspended. Activation gate refuses live agent when billing, routing, or providers are invalid.

### Phase 4 — Scheduling integrity

Provider-neutral `Scheduler` protocol. Cal.com adapter (slots, reserve, release, book, reschedule, cancel, reconcile). Redis lock + hold + recheck. Concurrent booking tests. Time zone/DST formatting.

### Phase 5 — Jobber CRM adapter

OAuth + PKCE + encrypted tokens + refresh lock + rotation. Capability matrix. Sync clients/requests/jobs/visits. HMAC webhooks (`X-Jobber-Hmac-SHA256`). Disconnect + `APP_DISCONNECT`. No invented availability.

### Phase 6 — Retell voice

Inbound webhook (agent select, reject, metadata, dynamic variables). Versioned tools with tenant from call mapping, never from caller args. Webhook verify + persist + async process. Agent template in git. Draft → simulate → publish → rollback. 40+ simulation cases in repo. Recording URLs never stored permanently.

### Phase 7 — Messaging, email, billing

Resend + Twilio adapters + Mailpit. Consent, STOP/START/HELP, idempotent deliveries. Stripe Checkout, Portal, meters (`identifier` = usage_record id), access gating from DB.

### Phase 8 — Dashboard

Public marketing/legal (templates labeled as such). Authenticated overview, calls, leads, appointments, agent config, integrations, team, billing, settings. Platform admin (no silent impersonation).

### Phase 9 — Reliability, privacy, observability

Outbox, DLQ, retention/export/deletion jobs, Sentry behind env, metrics, runbooks, threat model.

### Phase 10 — Tests, CI, Railway docs

Pytest (unit, API, RLS, webhooks, concurrent booking, billing, encryption). Vitest + a11y. Playwright e2e against fixtures. k6/locust load tests. CI on PRs. Staging deploy docs. **No auto-deploy production.**

---

## 5. Vertical slices (execution order)

1. Health + settings + logging  
2. Auth + tenancy + RLS proofs  
3. Org/location/hours/services/ZIP areas  
4. Onboarding persistence  
5. Scheduling holds + Cal.com fixture  
6. Live-call tools (identify, area, availability, book, lead, transfer, outcome)  
7. Retell inbound + webhooks + usage  
8. Jobber OAuth + sync  
9. Notifications  
10. Stripe  
11. Dashboard pages matching each API  
12. Agent publish quality gate  
13. Retention/export/deletion  
14. Platform admin + runbooks  
15. CI + Docker + Railway  

---

## 6. Quality gates (never skipped)

- No `TODO` / `FIXME` / `NotImplementedError` / fake success on a production path.
- Demo/mock providers require `APP_ENV=development` **and** `DEMO_MODE=true`. Production startup fails if demo mode is on.
- Publishing an agent fails if critical safety simulations fail, auth/isolation tests fail, booking integrity tests fail, or simulation pass rate is below **95%** with **zero** critical-safety failures.
- Coverage is reported; do not delete tests to go green.

---

## 7. Definition of done mapping

See `docs/ACCEPTANCE_MATRIX.md`. A requirement is `PASS` only with executed evidence, `BLOCKED_EXTERNAL` only with the exact owner action, or `FAIL`.
