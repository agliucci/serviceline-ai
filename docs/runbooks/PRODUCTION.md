# Production path

Do **not** turn on live Stripe, buy phone numbers, or deploy a production Railway environment until the owner explicitly approves each gate below.

## Prerequisites (staging must be green)

- [x] Staging API/web healthy
- [ ] Emergency call path verified (gas/CO → 911 script)
- [ ] Out-of-area ZIP verified (`99999`)
- [ ] Stripe **test** Checkout → Billing shows `active`
- [ ] Team invite joins existing org (not a new company)
- [ ] Book → Cal.com email + Jobber request

## Owner decisions (needed before production build)

1. **Domain** — e.g. `app.yourdomain.com` + `api.yourdomain.com` (or provide DNS access)
2. **Separate Railway project?** — recommended: `serviceline-ai-prod` (do not reuse staging secrets)
3. **Supabase** — new production Auth/DB project vs dedicated prod branch
4. **Stripe live** — create live products/prices/meter; never put `sk_live_` on staging
5. **Counsel** — Terms / Privacy / TCPA / recording / emergency scripts reviewed
6. **Twilio A2P** — required for production SMS confirmations
7. **Retell** — production agent + numbers (purchase needs explicit OK)

## Production bootstrap (after approval)

1. Create Railway project `serviceline-ai-prod` + Redis + Postgres (or Supabase Postgres).
2. New env file from `.env.example` with `APP_ENV=production`, `DEMO_MODE=false`, `ALLOW_DEMO_SEED=false`, live secrets.
3. Set custom domains on `api` / `web`; update `PUBLIC_*`, Jobber redirect, Retell webhooks/tools, Stripe live webhook.
4. `alembic upgrade head` on prod DB.
5. Deploy worker → api → web via `railway up --path-as-root` (same as staging).
6. Smoke: health, sign-in, Checkout (live), one approved test call.

## Rollback

- Redeploy previous Railway deployment.
- Stripe: pause subscription / portal; do not delete customers blindly.
- Retell: disable inbound number or point webhook at a holding page.
