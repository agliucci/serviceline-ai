# ServiceLine AI

**AI phone receptionist for HVAC companies.**

ServiceLine AI answers every call, books jobs into your calendar, syncs to Jobber, and gives your office a clear dispatch summary — so after-hours and busy-line calls turn into scheduled work instead of voicemail.

> Temporary product name. Branding is centralized (`PRODUCT_NAME` / web branding module) so renaming does not require a repo-wide find-and-replace.

---

## Why it exists

HVAC owners lose revenue when the phone rings and nobody can pick up. ServiceLine AI is built as a **production multi-tenant SaaS**, not a demo chatbot:

- **Answers** inbound calls with a Retell voice agent configured per company
- **Books** real appointments through Cal.com (no “fake booked” responses)
- **Creates** Jobber clients / requests after a confirmed booking
- **Surfaces** intent, urgency, outcome, transcript, and a short **dispatch summary** for the office
- **Bills** with Stripe (base plan + metered voice usage)
- **Confirms** appointments by email (and SMS when consent + Twilio are configured)

Tenant identity always comes from a verified session or the voice call mapping — never from a caller-supplied organization ID.

---

## Product tour

| Area | What operators get |
| --- | --- |
| **Calls** | List + detail with intent, urgency, outcome, summary, transcript, short-lived recording link |
| **Leads** | Qualified demand from the phone line |
| **Appointments** | Bookings synced from the voice path |
| **Integrations** | Retell, Cal.com, Jobber, Stripe, SMS/email status |
| **Team** | Invite dispatchers / admins with shareable invite links |
| **Settings** | Editable company profile (name, timezone, phone, email, website) |
| **Billing** | Stripe Checkout + Customer Portal |

---

## Architecture (high level)

```text
Caller ──PSTN──► Retell ──tools / webhooks──► FastAPI ──► Postgres (Supabase)
                                      │              ├── Redis (locks, Dramatiq)
                                      │              ├── Cal.com (slots + book)
                                      │              ├── Jobber (CRM sync)
                                      │              ├── Twilio / Resend (confirmations)
                                      │              └── Stripe (subscription + meters)
SvelteKit dashboard ── JWT session ──► FastAPI
```

| Layer | Stack |
| --- | --- |
| API | FastAPI, SQLAlchemy, Dramatiq workers |
| Web | SvelteKit 2 |
| Data | Supabase Postgres + Auth, Redis |
| Voice | Retell AI |
| Calendar | Cal.com |
| CRM | Jobber |
| Billing | Stripe |

Deep dive: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · plan: [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) · acceptance: [`docs/ACCEPTANCE_MATRIX.md`](docs/ACCEPTANCE_MATRIX.md)

---

## Quick start (local)

**Requirements:** Docker Desktop · Python 3.12 · Node.js 22 · pnpm · (optional) Supabase CLI

```bash
cp .env.example .env   # fill provider keys as needed
make setup             # deps, Docker services, migrate, demo seed (dev only)
make dev               # API + worker + web
```

| Service | URL |
| --- | --- |
| Web | http://localhost:5173 |
| API | http://localhost:8000/health |
| Mailpit (dev email) | http://localhost:8025 |

```bash
make lint
make typecheck
make test
make test-e2e
```

Provider setup notes live under [`docs/provider-setup/`](docs/provider-setup/).

---

## Repository layout

```text
apps/api/          FastAPI data plane + workers
apps/web/          SvelteKit marketing + tenant dashboard
config/retell/     Voice flow + post-call analysis schema
docs/              Architecture, plan, acceptance, provider setup
supabase/          SQL migrations
infra/             Deploy / compose helpers
```

---

## Safety & compliance notes

- **No mocks on production paths.** Demo seed refuses to run when `APP_ENV=production`.
- Legal / privacy / TCPA / PCI / SOC 2 pages are **templates for counsel review**, not compliance claims.
- Do not buy phone numbers, hit live Jobber, send real SMS/email, use Stripe **live**, or deploy production unless you explicitly intend to.

---

## License & status

Private product codebase. Built for U.S. residential / light-commercial HVAC service businesses.

Questions or interested in piloting? Open an issue or reach out via the contact path on your deployment.
