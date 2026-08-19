# ServiceLine AI — Risk Register

**Reference date:** 18 August 2026  
**Scoring:** Likelihood × Impact = 1–5 each. Residual risk assumes the listed control is implemented.

| ID | Risk | L | I | Score | Controls | Residual | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | Cross-tenant data leak | 3 | 5 | 15 | Immutable `organization_id`, RLS default-deny, API derives tenant from session/call mapping, identical 404s, automated isolation tests | 6 | Engineering |
| R02 | Double booking same slot | 4 | 4 | 16 | Cal.com reservation + Redis lock + recheck + idempotency + concurrent tests | 6 | Engineering |
| R03 | Fabricated booking from timeout | 3 | 5 | 15 | Tool statuses; book only after provider confirm; timeout → callback lead | 4 | Engineering |
| R04 | Duplicate webhook → duplicate usage/SMS/CRM | 4 | 4 | 16 | Persist provider event id/hash unique; outbox; Stripe meter `identifier` | 4 | Engineering |
| R05 | Webhook forgery | 3 | 5 | 15 | Raw-body HMAC (Retell, Jobber, Stripe); reject missing/stale signatures | 4 | Engineering |
| R06 | OAuth CSRF / token mix-up | 3 | 5 | 15 | State bound to org+user, PKCE S256, one-time state, encrypted tokens | 4 | Engineering |
| R07 | Jobber refresh-token loss (rotation) | 4 | 3 | 12 | Store new refresh token under lock; revoked → degraded + reconnect UX | 6 | Engineering |
| R08 | Prompt injection / tool-arg tenant spoof | 4 | 5 | 20 | Ignore caller org IDs; server policy; no secret data in tool outputs; simulation cases | 8 | Engineering |
| R09 | Emergency mis-handling | 2 | 5 | 10 | Conservative 911 script; no diagnosis; tenant review attestation; safety tests block publish | 6 | Product + tenant |
| R10 | TCPA / recording / state-law claims | 3 | 5 | 15 | Privacy-preserving defaults; labeled legal templates; no compliance claims in product copy | 10 | Legal (external) |
| R11 | PCI via voice | 2 | 5 | 10 | Agent never collects PAN; payment links only if later introduced | 3 | Engineering |
| R12 | PII in logs / recordings leaked | 3 | 4 | 12 | Redaction; no stored recording URLs; role-gated playback; retention jobs | 6 | Engineering |
| R13 | Stripe double billing | 3 | 4 | 12 | Immutable usage + meter identifier; reconcile job | 4 | Engineering |
| R14 | Live charges during development | 3 | 3 | 9 | No number buy/deploy/live Stripe/Jobber mutate without permission; demo seed blocked in prod | 4 | Engineering |
| R15 | Retell SMS cannot send custom transactional copy | 5 | 3 | 15 | Twilio adapter; Retell SMS documented as in-call/chat; A2P is BLOCKED_EXTERNAL | 8 | Owner accounts |
| R16 | Jobber marketplace rejection | 3 | 2 | 6 | Private/custom integration first; document review bar; handle APP_DISCONNECT anyway | 4 | Owner |
| R17 | Python 3.14 incompatibility | 4 | 3 | 12 | Pin 3.12 in Docker and `requires-python` | 2 | Engineering |
| R18 | SvelteKit 3 preview breakage | 3 | 3 | 9 | Stay on Kit 2 stable | 2 | Engineering |
| R19 | Railway single-region Redis loss | 2 | 4 | 8 | Staging/prod runbooks; rebuild from Postgres source of truth; locks fail closed | 6 | DevOps |
| R20 | Activation with incomplete config | 3 | 4 | 12 | Launch checklist gate; no live agent without billing+routing+provider health | 4 | Engineering |
| R21 | Service-role key in browser bundle | 2 | 5 | 10 | CI grep; SvelteKit only anon key; API holds service role | 3 | Engineering |
| R22 | Last owner removed | 2 | 4 | 8 | DB + API last-owner protection tests | 2 | Engineering |
| R23 | Demo data in production | 2 | 5 | 10 | Seed refuses unless development + ALLOW_DEMO_SEED; startup crash if DEMO_MODE in production | 3 | Engineering |
| R24 | Unbounded worker retries | 3 | 3 | 9 | max_retries, age limit, DLQ dashboard | 3 | Engineering |
| R25 | Supply-chain / secrets in git | 2 | 5 | 10 | gitleaks, dependency review, `.env` gitignored, `.env.example` only | 4 | Engineering |
| R26 | Cal.com API version drift | 3 | 3 | 9 | Pin `cal-api-version: 2024-09-04`; contract tests | 4 | Engineering |
| R27 | Jobber API version sunset | 2 | 3 | 6 | Pin `2025-04-16`; monitor changelog; 12-month support window | 4 | Engineering |
| R28 | Accessibility lawsuits / unusable dashboard | 3 | 3 | 9 | Semantic markup, keyboard, contrast, vitest a11y checks | 6 | Engineering |
| R29 | Staging ≠ production config | 3 | 4 | 12 | Env reference, startup validation, documented Railway services | 6 | DevOps |
| R30 | Owner legal review not done | 5 | 4 | 20 | Templates labeled; launch checklist requires counsel | BLOCKED_EXTERNAL | Owner |

---

## Charge / mutation freeze

Until the owner explicitly authorizes:

- No Retell/Twilio number purchase  
- No A2P / SMS add-on submission  
- No Stripe live mode  
- No live Jobber writes  
- No Railway production deploy  
- No git push to remote  
- No real SMS/email to real recipients  

Violations are treated as incidents.
