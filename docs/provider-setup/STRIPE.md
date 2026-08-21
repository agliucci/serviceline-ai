# Stripe setup

API version `2025-10-29.clover`. Use **Billing Meters**, not deprecated usage records. **Test mode only** until the owner explicitly allows live.

## Dashboard setup (test mode)

1. Create Product **ServiceLine AI Base** with a monthly Price → `STRIPE_PRICE_BASE_MONTHLY` (e.g. $149.99).
2. Create Product **ServiceLine AI Pro** with a monthly Price → `STRIPE_PRICE_PRO_MONTHLY` (e.g. $299.99).
3. (Optional later) Create a Billing Meter with `event_name` = `STRIPE_METER_EVENT_NAME` (`billable_voice_seconds`).
4. Developers → API keys → `STRIPE_SECRET_KEY` (`sk_test_…`) and `STRIPE_PUBLISHABLE_KEY` (`pk_test_…`).
5. Customer Portal settings → enable cancel/update payment / plan switching → optional Configuration ID → `STRIPE_CUSTOMER_PORTAL_CONFIGURATION_ID`.
6. Webhooks → endpoint  
   `https://<PUBLIC_API_BASE>/api/v1/webhooks/stripe`  
   Events: `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid`, `invoice.payment_failed`.  
   Copy signing secret → `STRIPE_WEBHOOK_SECRET` (`whsec_…`).

## App behavior

- `POST /api/v1/billing/checkout` — Stripe Checkout (subscription); body `{ "plan": "base"|"pro" }`; org + plan in metadata.
- `POST /api/v1/billing/portal` — Customer Portal (requires existing customer).
- `GET /api/v1/billing/status` — DB status only.
- Webhook upserts `billing_accounts` + `subscription_snapshots` (idempotent on `stripe_event_id`).
- Meter event `identifier` = `usage_records.id`. On `call_ended`, API enqueues `stripe.submit_meter`; worker submits via `stripe.billing.MeterEvent.create` (skipped until the org has a Stripe customer from Checkout).

## Local tip

Point the webhook at your ngrok host (`PUBLIC_API_BASE`) so Checkout completion updates `/app/billing` without the Stripe CLI.
