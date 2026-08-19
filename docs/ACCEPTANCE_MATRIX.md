# ServiceLine AI — Acceptance Matrix

**Reference date:** 18 August 2026  
**Legend:** `PASS` (evidence), `FAIL`, `BLOCKED_EXTERNAL` (exact owner action), `IN_PROGRESS`, `NOT_STARTED`.

Nothing is `PASS` from screenshots or unexecuted code.

---

## A. Product mission

| ID | Criterion | Status | Evidence / blocker |
| --- | --- | --- | --- |
| A01 | Inbound AI receptionist for US HVAC, English | IN_PROGRESS | Implementation |
| A02 | Identifies as automated; tenant company name | IN_PROGRESS | Agent spec + tests |
| A03 | Interruptions, pauses, unclear speech, corrections, frustration | IN_PROGRESS | Simulation cases |
| A04 | Tenant knowledge only; no invented facts | IN_PROGRESS | Tools + agent rules |
| A05 | Identify new/returning customers | IN_PROGRESS | `identify_customer` |
| A06 | Collect name, phone, address, ZIP, contact method, problem | IN_PROGRESS | Lead schema + cases |
| A07 | Service-area check before claiming coverage | IN_PROGRESS | `check_service_area` |
| A08 | Intent classes: routine/urgent/emergency/after-hours/sales/maintenance/install/cancel/reschedule/warranty/non-service | IN_PROGRESS | Domain + cases |
| A09 | Genuine availability; holds; book/reschedule/cancel | IN_PROGRESS | Cal.com scheduler |
| A10 | CRM create/update for supported objects | IN_PROGRESS | Jobber adapter |
| A11 | Transactional messages only after consent | IN_PROGRESS | Notifications |
| A12 | Transfer or safe fallback | IN_PROGRESS | Routing |
| A13 | Structured post-call outcome + dashboard | IN_PROGRESS | Calls UI |
| A14 | Usage for billing | IN_PROGRESS | usage_records + Stripe meters |
| A15 | Never invent availability, prices, coverage, booking, transfer | IN_PROGRESS | Tool contracts |

---

## B. Engineering / repo

| ID | Criterion | Status | Evidence / blocker |
| --- | --- | --- | --- |
| B01 | Documented architecture, ADRs, threat model | IN_PROGRESS | `docs/` |
| B02 | Required directory structure | IN_PROGRESS | repo |
| B03 | `make setup/dev/lint/typecheck/test/test-e2e/test-all` | IN_PROGRESS | Makefile |
| B04 | `.env.example` complete, no secrets | IN_PROGRESS | file |
| B05 | Migrations from empty DB | NOT_STARTED | |
| B06 | Demo seed only in development | NOT_STARTED | |
| B07 | CI on PRs, no auto prod deploy | NOT_STARTED | |
| B08 | Docker images build | NOT_STARTED | |
| B09 | Railway staging docs | NOT_STARTED | |

---

## C. AuthZ / tenancy (must be proven by tests)

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| C01 | Cannot read other org | NOT_STARTED | |
| C02 | Cannot mutate other org | NOT_STARTED | |
| C03 | Viewer cannot dispatcher/admin actions | NOT_STARTED | |
| C04 | Dispatcher cannot billing/ownership | NOT_STARTED | |
| C05 | Admin cannot remove last owner | NOT_STARTED | |
| C06 | Tenant roles cannot hit platform admin | NOT_STARTED | |
| C07 | UUID guess does not distinguish missing vs forbidden | NOT_STARTED | |
| C08 | Webhooks/workers cannot cross tenants | NOT_STARTED | |

---

## D. Onboarding & activation

| ID | Criterion | Status |
| --- | --- | --- |
| D01 | 20-step resumable wizard | NOT_STARTED |
| D02 | States: incomplete, test, paused, active, degraded, suspended | NOT_STARTED |
| D03 | No live activation if config/billing/routing/providers invalid | NOT_STARTED |

---

## E. Retell

| ID | Criterion | Status | Blocker |
| --- | --- | --- | --- |
| E01 | Provision agents/flows/numbers/KB/tests/versions | NOT_STARTED | Retell API key + optional number purchase |
| E02 | Draft → validate → simulate → quality gate → atomic publish → rollback | NOT_STARTED | |
| E03 | Inbound routing + reject disabled | NOT_STARTED | |
| E04 | All listed live-call tools | NOT_STARTED | |
| E05 | Webhook verify + persist + async | NOT_STARTED | |
| E06 | ≥40 simulation cases in git + upload/run script | NOT_STARTED | Retell account for live sim |
| E07 | Emergency script + tenant review notice | NOT_STARTED | |

---

## F. Scheduling / Jobber / messaging / billing

| ID | Criterion | Status | Blocker |
| --- | --- | --- | --- |
| F01 | Cal.com scheduler complete or faithful fixture | NOT_STARTED | Cal.com API key for live |
| F02 | Concurrent exclusive slot | NOT_STARTED | |
| F03 | Duplicate tool ≠ duplicate appointment | NOT_STARTED | |
| F04 | Jobber OAuth PKCE, refresh rotate, disconnect | NOT_STARTED | Jobber developer app |
| F05 | Jobber capability matrix honest | NOT_STARTED | |
| F06 | Twilio transactional SMS + consent + opt-out | NOT_STARTED | Twilio + A2P |
| F07 | Resend email | NOT_STARTED | Resend API key |
| F08 | Stripe Checkout, Portal, meters, webhooks, access policy | NOT_STARTED | Stripe test keys |

---

## G. Production acceptance scenarios (§22)

| # | Scenario | Status | Evidence / blocker |
| --- | --- | --- | --- |
| 1 | Signup → Stripe test pay → onboard → test agent → activation ready | NOT_STARTED | Stripe test + Retell |
| 2 | Two orgs isolated | NOT_STARTED | |
| 3 | In-area routine book real slot | NOT_STARTED | Cal.com or fixture |
| 4 | Two callers cannot take same slot | NOT_STARTED | |
| 5 | Duplicate tool no duplicate appt | NOT_STARTED | |
| 6 | Duplicate webhook no duplicate side effects | NOT_STARTED | |
| 7 | Calendar timeout → callback, no fake book | NOT_STARTED | |
| 8 | Jobber token refresh/rotate/retry | NOT_STARTED | Jobber app or fixture |
| 9 | Revoked Jobber → degraded + reconnect | NOT_STARTED | |
| 10 | After-hours routing | NOT_STARTED | |
| 11 | Human request transfer or fallback | NOT_STARTED | |
| 12 | Failed transfer → durable callback | NOT_STARTED | |
| 13 | Emergency flow | NOT_STARTED | |
| 14 | Prompt injection blocked | NOT_STARTED | |
| 15 | Viewer cannot change agent | NOT_STARTED | |
| 16 | Dispatcher cannot billing admin | NOT_STARTED | |
| 17 | Owner invite/remove staff | NOT_STARTED | |
| 18 | Last owner cannot drop self without transfer | NOT_STARTED | |
| 19 | Payment failure changes service state | NOT_STARTED | Stripe test |
| 20 | Cancel sub does not destroy data | NOT_STARTED | |
| 21 | Usage to Stripe once | NOT_STARTED | Stripe test |
| 22 | Authorized recording URL when enabled | NOT_STARTED | Retell recording |
| 23 | Unauthorized cannot get recording/transcript | NOT_STARTED | |
| 24 | Deletion request + audit | NOT_STARTED | |
| 25 | All tests from clean checkout | NOT_STARTED | |
| 26 | Staging via documented steps | BLOCKED_EXTERNAL | Railway project, DNS, secrets |
| 27 | Restore previous agent version | NOT_STARTED | Retell |
| 28 | Retry failed webhooks/jobs | NOT_STARTED | |
| 29 | Prod bundle has no server secrets | NOT_STARTED | |
| 30 | No demo/mock on production path | NOT_STARTED | |

---

## H. External blockers (owner)

| Item | Manual action |
| --- | --- |
| Supabase | Create project; copy URL, anon, service role, JWT secret |
| Retell | API key with webhook badge; do **not** buy numbers until permitted |
| Stripe | Test keys, webhook secret, products/prices/meter IDs in env |
| Cal.com | API key `cal_...`, event type IDs per tenant |
| Jobber | Developer app, client id/secret, redirect URI, scopes, webhook URL |
| Resend | API key + from domain |
| Twilio | Account SID, auth token, from number; US A2P 10DLC for production SMS |
| Railway | Project, Redis, env, domains; **no prod deploy until permitted** |
| DNS/TLS | Staging/prod hostnames |
| Legal | Counsel review of Terms, Privacy, TCPA, recording, emergency scripts |
| Git remote | Push only when asked |

Update this matrix in every phase via `docs/BUILD_STATUS.md`.
