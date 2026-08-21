# Production path

**Domain:** `getserviceline.ai`  
**Project:** `serviceline-ai-prod`

| Surface | URL |
| --- | --- |
| App | https://app.getserviceline.ai |
| API | https://api.getserviceline.ai |

## Stripe live (configured)

- Product: ServiceLine AI Base (`$99/mo` price `price_1U70UD…`)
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

- [ ] DNS records above in Porkbun (then wait for TLS)
- [ ] Supabase Auth Site URL = `https://app.getserviceline.ai` + redirect `https://app.getserviceline.ai/**`
- [ ] Jobber Developer app redirect URI += `https://api.getserviceline.ai/api/v1/integrations/jobber/callback`
- [ ] Rotate Stripe live secret (it was pasted in chat) after cutover if desired
- [ ] Point Retell at prod API only when ready to leave staging

## Smoke after DNS is green

1. Open https://app.getserviceline.ai → sign in / onboard  
2. Billing → Subscribe (live card — real charge at $99)  
3. Connect Jobber  
4. Point Retell → one test call  

## Rollback

- Redeploy previous Railway deployment.
- Point DNS away or remove custom domains.
- Stripe: pause live subscriptions if needed.
