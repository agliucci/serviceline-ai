# Production path

**Domain:** `getserviceline.ai`  
**Project:** `serviceline-ai-prod`

| Surface | URL |
| --- | --- |
| App | https://app.getserviceline.ai |
| API | https://api.getserviceline.ai |

## Stripe live (configured)

- Base: `$149.99/mo` → `STRIPE_PRICE_BASE_MONTHLY`
- Pro: `$299.99/mo` → `STRIPE_PRICE_PRO_MONTHLY` (`price_1U70mBQpHmQ2mZiOuk4GBrdo`)
- Trial: `STRIPE_TRIAL_PERIOD_DAYS=30` (first month free via Checkout)
- Meter: `billable_voice_seconds`
- Webhook: `https://api.getserviceline.ai/api/v1/webhooks/stripe`
- Live secret + publishable keys set on Railway api/worker (not in git)

## Porkbun DNS

| Type | Host | Value |
| --- | --- | --- |
| CNAME | `app` | `wdrkvsku.up.railway.app` |
| CNAME | `api` | `h99ewqma.up.railway.app` |
| TXT | `_railway-verify.app` | `railway-verify=09fbb1d061cc9b7e42ad86352156eda290b8f5d17c415b68abb929c58e6ffa3e` |
| TXT | `_railway-verify.api` | `railway-verify=52a2df512edc48ed76c03575f32a3802564edd1bf45b011b8f584b7b80edae06` |

## Still needed from you

- [ ] Rotate Stripe live secret (it was pasted in chat) after cutover if desired
- [ ] Point Retell at prod API only when ready to leave staging
- [ ] Customer Portal: allow switching between Base and Pro prices

## Smoke after DNS is green

1. Open https://app.getserviceline.ai → sign in / onboard  
2. Billing → choose Base or Pro → Subscribe (live card — trial then charge)  
3. Connect Jobber  
4. Point Retell → one test call  

## Rollback

- Redeploy previous Railway deployment.
- Point DNS away or remove custom domains.
- Stripe: pause live subscriptions if needed.
