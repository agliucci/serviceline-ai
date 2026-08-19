# ServiceLine AI — Architecture

**Reference date:** 18 August 2026  
**Brand:** ServiceLine AI (centralized; rename without sweeping code edits)

---

## 1. System context

HVAC companies (tenants) subscribe to a multi-tenant SaaS. Each tenant may have multiple locations and phone numbers. An inbound PSTN call to a provisioned number is answered by a Retell voice agent that is configured from tenant data. The agent calls FastAPI **tools**. FastAPI is the system of record for leads, appointments, usage, and authorization. Cal.com is the exclusive-slot calendar. Jobber is the field-service CRM. Stripe bills a monthly base plus billable voice seconds.

```text
Caller ──PSTN──► Retell ──tools/webhooks──► FastAPI ──► Postgres (Supabase)
                                      │              ├── Redis (locks, rate limit, Dramatiq)
                                      │              ├── Cal.com (availability, hold, book)
                                      │              ├── Jobber (clients, requests, jobs, visits)
                                      │              ├── Twilio (transactional SMS)
                                      │              ├── Resend (transactional email)
                                      │              └── Stripe (Checkout, Portal, meters)
SvelteKit ──cookie session──► FastAPI (and Supabase Auth for identity only)
```

n8n is **not** on the live-call path.

---

## 2. Process layout (Railway)

| Service | Role |
| --- | --- |
| `web` | SvelteKit Node adapter. Public site + dashboard. No provider secrets except Supabase anon key + site URL. |
| `api` | FastAPI/Uvicorn. Tools, webhooks, dashboard API, health. |
| `worker` | Dramatiq worker + periodiq scheduler. Outbox, CRM sync, usage, retention, notifications. |
| `redis` | Broker, locks, cache, rate limits. |
| `postgres` | Supabase-hosted. Local: Docker Postgres matching migrations. |

API and worker share the same Docker image; `PROCESS_ROLE=api|worker`.

---

## 3. Bounded contexts

1. **Identity & tenancy** — users, memberships, invitations, roles, org switch.  
2. **Business configuration** — locations, hours, holidays, services, ZIP rules, fees, emergency/routing, transfer destinations, knowledge base.  
3. **Voice operations** — numbers, agent versions, inbound routing, tools, call/event/analysis.  
4. **Demand** — contacts, leads, appointments, holds.  
5. **Integrations** — connections, encrypted credentials, mappings, webhooks, outbox.  
6. **Billing** — Stripe customer, snapshots, immutable usage, access policy.  
7. **Privacy** — retention, export, deletion, recording policy, audit.  
8. **Platform** — org status, DLQ, provider health, retries (no silent impersonation).

---

## 4. Multi-tenancy and authorization

- Every tenant table has immutable `organization_id`.
- RLS: default deny; `authenticated` policies use `app.current_organization_id` / JWT claims set only by trusted server code. Service role is API/worker only.
- API derives user from verified Supabase JWT (or service-to-service HMAC for Retell tools after mapping the Retell `call_id` → organization). **Caller-supplied organization IDs are ignored.**
- Roles: `owner`, `admin`, `dispatcher`, `viewer`, internal `platform_admin` (allowlisted user IDs in env, not a tenant role).
- UUID guessing returns the same 404 for missing and cross-tenant resources.

---

## 5. Call path (happy and failure)

1. PSTN hits Retell number.  
2. Retell POSTs inbound webhook (`call_inbound`). API verifies signature, looks up `phone_numbers.e164`, rejects unknown/suspended/disabled, selects published agent, injects **string** dynamic variables (company name, timezone, disclosure, location label — not secrets), sets `metadata` with internal `organization_id`, `location_id`, `correlation_id`.  
3. Agent speaks; custom tools POST to `/api/v1/voice/tools/{name}` with Retell call object. API verifies signature, loads call mapping, executes domain service with timeouts. Tool results are compact enums: `confirmed | unavailable | invalid | temporary_failure | requires_human`.  
4. Booking: Redis lock on `(organization_id, scheduler_resource, slot_start)` → Cal.com reserve → recheck → book with idempotency → persist appointment → outbox CRM/notifications. Never say “booked” until provider confirms.  
5. Calendar timeout: save callback lead, notify staff, return `temporary_failure`. No booking claim.  
6. `call_ended` / `call_analyzed` webhooks persist then enqueue. Usage created once from finalized duration.  
7. Duplicate webhooks: unique provider event id / hash; no duplicate leads, appointments, messages, or meter events.

Emergency (fire, gas leak, CO, medical, immediate danger): configured script directs caller to 911 / local emergency services. AI does not diagnose. Tenants must review scripts (product copy, not a legal warranty).

---

## 6. Provider adapters

Interfaces live in `apps/api/app/integrations/protocols.py`. Domain services depend on protocols, not SDKs.

| Protocol | First adapter | Notes |
| --- | --- | --- |
| `VoiceProvider` | Retell | Agents, flows, numbers, KB, tests, recordings (fresh URL). |
| `Scheduler` | Cal.com | Availability, hold, release, book, reschedule, cancel, health. |
| `CrmProvider` | Jobber | Clients, requests, jobs, visits; **not** exclusive-slot authority. |
| `SmsProvider` | Twilio (+ capture in dev) | Transactional templates, STOP/START/HELP. |
| `EmailProvider` | Resend (+ Mailpit in dev) | Transactional only. |
| `BillingProvider` | Stripe | Checkout, Portal, meters, webhooks. |

Demo adapters exist only when `DEMO_MODE=true` and `APP_ENV` is `development` or `test`.

---

## 7. Data and time

- UUID primary keys; provider IDs in separate columns + mappings table.  
- UTC timestamps; IANA zone conversion at speech, UI, and calendar boundaries. Never a fixed UTC offset for appointments.  
- `Decimal` for money.  
- Optimistic `version` on mutable config aggregates.  
- Soft delete only for recoverable tenant records that must remain for audit; events are immutable.  
- OAuth tokens encrypted with versioned data-encryption keys (AES-256-GCM). `CREDENTIAL_ENCRYPTION_KEY` is outside the DB. Rotation utility re-wraps ciphertext.  
- Recording URLs are not stored. Playback: authorized role → Retell retrieve → short-lived URL to client.

---

## 8. Background work

Dramatiq actors:

- `process_webhook_event`
- `drain_outbox`
- `sync_crm_record`
- `submit_usage_to_stripe`
- `expire_appointment_holds`
- `send_notification`
- `run_retention`
- `process_data_export`
- `process_data_deletion`
- `reconcile_appointments`
- `refresh_oauth_tokens` (per-connection Redis lock)

Policies: bounded retries with jitter, age limits, DLQ, no work buried in the web process after request return (except enqueue).

Transactional outbox: domain commit writes `outbox_events`; worker publishes.

---

## 9. Billing access policy

Database subscription status gates live telephony.

| Stripe-ish status | Live agent | Dashboard | Export |
| --- | --- | --- | --- |
| `trialing` (only if configured) | yes, if activation checklist passes | yes | yes |
| `active` | yes | yes | yes |
| `past_due` | grace then degraded (no new live calls after grace) | yes | yes |
| `unpaid` | suspended | yes | yes |
| `paused` | suspended | yes | yes |
| `canceled` / `incomplete_expired` | suspended | read + export until retention elapses | until retention |
| `incomplete` | no live activation | billing only | no |

Cancellation does **not** delete data. Deletion is an explicit workflow.

Usage: immutable `usage_records` from finalized Retell call duration (billable seconds). Stripe meter event `identifier` = `usage_records.id` so retries cannot double-count.

---

## 10. Frontend

SvelteKit 2, TypeScript strict, Tailwind 4. Auth: `@supabase/ssr` HTTP-only cookies. Protected `+page.server.ts` loaders call FastAPI with the user JWT. No provider tokens in the browser. Responsive layouts, real empty/error/partial states, WCAG-oriented contrast and keyboard support.

Platform admin is a separate route tree gated by `platform_admin` allowlist, not a tenant role toggle.

---

## 11. Security controls (implementation)

See `docs/THREAT_MODEL.md`. Highlights: RLS + API authz, webhook signatures on raw body, OAuth state + PKCE bound to org, encrypted tokens, prompt-injection policy in agent spec (tools still enforce server policy), parameterized SQL, CSP/security headers, CSRF on cookie mutations, rate limits, redacted logs, startup fail-closed on missing secrets in production.

---

## 12. Observability

JSON logs: `env`, `version`, `request_id`, `organization_id`, `call_id`, `job_id`, `provider_event_id`. Never log transcripts, street addresses, tokens, Authorization headers, webhook secrets, or full phone numbers by default (last-4 only). Sentry optional via env. `/health/live` and `/health/ready` (DB + Redis).
