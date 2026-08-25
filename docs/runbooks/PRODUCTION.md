# Production path

**Domain:** `getserviceline.ai`  
**Project:** `serviceline-ai-prod`


| Surface | URL                                                            |
| ------- | -------------------------------------------------------------- |
| App     | [https://app.getserviceline.ai](https://app.getserviceline.ai) |
| API     | [https://api.getserviceline.ai](https://api.getserviceline.ai) |


## Stripe live (configured)

- Base: `$149/mo` → `STRIPE_PRICE_BASE_MONTHLY` (`price_1U70UDQpHmQ2mZiOwLq6hKeV`)
- Pro: `$299/mo` → `STRIPE_PRICE_PRO_MONTHLY` (`price_1U7121QpHmQ2mZiOzjQCM9uF`)
- Display is $149 / $299; live Stripe Prices are still $149.99 / $299.99 until new Price IDs are created and env updated
- Trial: `STRIPE_TRIAL_PERIOD_DAYS=30` on Checkout (first month free)
- Meter: `billable_voice_seconds`
- Webhook: `https://api.getserviceline.ai/api/v1/webhooks/stripe`
- Customer Portal config (live): `STRIPE_CUSTOMER_PORTAL_CONFIGURATION_ID=bpc_1U714mQpHmQ2mZiOrDoNFn2o` — do not use test-mode `bpc_…` IDs
- Marketing walkthrough CTA: `PUBLIC_BOOKING_URL=https://cal.com/aliucci` on web
- Support: `PUBLIC_SUPPORT_EMAIL=alessandro@getserviceline.ai` on web
- Analytics: `PUBLIC_GA_MEASUREMENT_ID=G-CSQRR8E9MN` on web; GA4 `sign_up` fires once after Stripe trial/subscription is confirmed (Checkout return + billing ready)
- Live secret + publishable keys set on Railway api/worker (not in git)

## Retell → production (do this when leaving staging)

Base: `https://api.getserviceline.ai`


| Purpose                | URL                                                            |
| ---------------------- | -------------------------------------------------------------- |
| Agent / call webhooks  | `https://api.getserviceline.ai/api/v1/webhooks/retell`         |
| Inbound number routing | `https://api.getserviceline.ai/api/v1/webhooks/retell/inbound` |
| Custom tools           | `https://api.getserviceline.ai/api/v1/voice/tools/<name>`      |


Also ensure prod Railway has `RETELL_API_KEY`, `RETELL_TEMPLATE_AGENT_ID`, and `PUBLIC_API_URL=https://api.getserviceline.ai`.

**Important:** The staging phone `(413) 423-0389` / agent currently mapped to staging DB. Either provision a **new** prod agent/number for your prod org, or deliberately remapped after you onboard on prod — do not leave one number pointing at staging while expecting prod dashboard data.

## Still open

- [x] Auto-buy Retell number after Stripe trial (`RETELL_ALLOW_NUMBER_PURCHASE=true`)
- [x] Mandatory first-run onboarding (Stripe trial in-flow before dashboard)
- [x] Onboard on prod → trial → number → forward → finish → dashboard smoke call
- [x] Stripe Customer Portal: allow switching Base ↔ Pro
- [x] Optional: rotate Stripe live secret (was pasted in chat)
- [x] Optional: Twilio A2P if sending real SMS at scale

## Rollback

- Redeploy previous Railway deployment.
- Point DNS away or remove custom domains.
- Stripe: pause live subscriptions if needed.
- Point Retell back to staging API if needed.

