# Operations, launch, and remaining runbooks

**Date:** 18 August 2026

## Local development

See root `README.md`. `make setup` then `make dev`. Mailpit: http://localhost:8025. API docs: http://localhost:8000/docs (disabled in production).

## Environment variables

Every variable is in `.env.example` with comments. Production startup fails if `DEMO_MODE` is true or encryption/JWT secrets still say `replace-`.

## Data retention and deletion

Defaults: recording storage **off**, transcript storage on, 90-day retention. `data_deletion_requests` schedule removal; `data_export_requests` produce expiring artifacts. Canceled subscriptions keep export access for `CANCELED_ACCOUNT_RETENTION_DAYS`.

## Recording and disclosure

AI disclosure default on. Recording disclosure text is tenant-configured. Tenants must attest jurisdiction review (`jurisdiction_attested_at`). This is not legal advice.

## Incident response

1. Disable live numbers (`phone_numbers.status=disabled`) or pause agents.  
2. Rotate `CREDENTIAL_ENCRYPTION_KEY` only with the rotation utility after wrapping new data keys.  
3. Preserve `audit_logs` and `webhook_events`.  
4. Notify affected tenants; do not claim regulatory compliance in notices without counsel.

## Backup and restore

Supabase PITR / daily backups. Redis is lock/queue state and can be rebuilt. After restore, drain `outbox_events` and reconcile `usage_records` against Stripe meter identifiers.

## Billing reconciliation

Compare `usage_records.stripe_meter_identifier` to Stripe meter events. Identifier is the usage row UUID. Never resubmit a new identifier for the same `call_id`.

## OAuth reconnection (Jobber)

On refresh failure or `APP_DISCONNECT`, set connection `degraded`/`revoked`, delete ciphertext, prompt owner/admin to reconnect. Call `appDisconnect` when the user disconnects from our UI.

## Customer onboarding

Wizard steps 1–20 persist in `organizations.onboarding_state`. Activation requires billing status that allows live telephony, transfer destination, and a published-or-test agent. Test mode may use the demo scheduler only when `DEMO_MODE` is on.

## Platform administrator

`PLATFORM_ADMIN_USER_IDS`. No silent impersonation. 404 for everyone else.

## Launch checklist (owner)

- [ ] Counsel reviewed Terms, Privacy, TCPA, recording, emergency scripts  
- [ ] Stripe live products/prices/meter configured in env  
- [ ] Retell account + webhook-badge API key  
- [ ] Explicit permission before buying numbers  
- [ ] Twilio A2P for production SMS  
- [ ] Jobber private app + webhook URL  
- [ ] Cal.com event types  
- [ ] Railway staging green  
- [ ] DNS/TLS  
- [ ] `DEMO_MODE=false`  
- [ ] Manual test call on staging  

See also `docs/runbooks/PRODUCTION.md`.

## Manual QA

Walk `docs/ACCEPTANCE_MATRIX.md` section G with Stripe test mode and Retell test agent. Do not skip isolation and double-book tests.

## Known limitations

- Cal.com is the exclusive-slot authority; Jobber visits are sync-after-confirm.  
- Retell `createSMSChat` is not used for templated confirmations (Twilio is).  
- SvelteKit 3 not used (preview).  
- Python 3.14 not used.  
- Impersonation omitted.  
- Live Retell simulations need `RETELL_API_KEY` (BLOCKED_EXTERNAL).  
- Production deploy BLOCKED_EXTERNAL.

## External accounts

See Implementation Plan §2.3–2.4. No number purchase, live Stripe, live Jobber writes, Railway production, or git push without permission.
