# Retell setup

Docs consulted: 20 August 2026 — https://docs.retellai.com

## What you do (account)

1. Open [https://dashboard.retellai.com](https://dashboard.retellai.com) and create / sign in.
2. Go to **API Keys** (or Settings → API Keys).
3. Create a key. Prefer a key that shows the **webhook** badge (needed later for signed webhooks).
4. Copy the key.

## What you put in this project

In the repo root `.env`:

```bash
RETELL_API_KEY=key_xxxxxxxx
RETELL_API_BASE=https://api.retellai.com
RETELL_ALLOW_NUMBER_PURCHASE=false
# Golden agent cloned for each tenant on onboarding Activate
RETELL_TEMPLATE_AGENT_ID=agent_xxxxxxxx
```

Leave `RETELL_ALLOW_NUMBER_PURCHASE=false` until the owner explicitly allows buying a number.

Onboarding **Activate** clones `RETELL_TEMPLATE_AGENT_ID` into a new Retell agent (same conversation flow + analysis fields, webhook = `PUBLIC_API_URL`), writes `voice_agents`, and optionally saves an existing number from the phone step as `pending` (never auto-buys).

## Stable public URL (local dev)

Free `localhost.run` hosts rotate and die often. Prefer **ngrok** with the free static domain:

1. Install: `brew install ngrok/ngrok/ngrok` (already done if you followed setup).
2. Sign up: https://dashboard.ngrok.com/signup
3. Copy your authtoken from https://dashboard.ngrok.com/get-started/your-authtoken  
   Run once: `ngrok config add-authtoken <token>`
4. Claim / copy your free domain from https://dashboard.ngrok.com/domains  
   (looks like `something.ngrok-free.app` or `something.ngrok-free.dev`)
5. Put it in repo `.env`:

```bash
PUBLIC_API_BASE=https://something.ngrok-free.app
NGROK_DOMAIN=something.ngrok-free.app
```

6. With the API on port 8000: `make tunnel`
7. Point Retell webhook + all Function URLs at `PUBLIC_API_BASE` (paths unchanged).

Restart:

```bash
# Ctrl+C first
cd ~/Projects/serviceline-ai
make dev
```

Then open **Integrations** in the app → **Test Retell connection**.

## Number purchase (after Stripe trial)

With `RETELL_ALLOW_NUMBER_PURCHASE=true` on api/worker:

1. Customer finishes onboarding (agent cloned; **no** number bought yet).
2. Customer starts Stripe Checkout trial/subscription.
3. Stripe webhook (`trialing` / `active`) enqueues `retell.provision_phone`.
4. Worker calls Retell `phone_number.create`, binds inbound agent, sets inbound webhook to  
   `$PUBLIC_API_URL/api/v1/webhooks/retell/inbound`, saves `phone_numbers` with `provider_number_id`.
5. Dashboard **Agent → Connect your business number** shows the ServiceLine number + forwarding guide.

Area code preference: onboarding / Agent preferred area code → business phone NPA → ZIP3 hint map.

## What we do NOT do yet

- Auto-configure the customer’s carrier forwarding (they must set Busy/No-answer/Always themselves)  
- Number porting into Retell  

## Phone number (owned)

With explicit owner permission we purchased:

- E.164: `+14134230389` / `(413) 423-0389`
- Bound to agent `agent_28c9906364941a0c87cd4ddaa2`
- Inbound webhook: `$PUBLIC_API_BASE/api/v1/webhooks/retell/inbound`
- Mapped in DB to org Agliucci9 HVAC (`status=active`)

Release the number in Retell (or via API) to stop the ~$2/mo fee.

## After the key works

Webhook URLs (use your stable `PUBLIC_API_BASE`):

- Agent / call events: `https://<your-api-host>/api/v1/webhooks/retell`
- Inbound number routing: `https://<your-api-host>/api/v1/webhooks/retell/inbound`
- Custom tools: `https://<your-api-host>/api/v1/voice/tools/<name>`

Flow spec in repo: `config/retell/flow-specification/receptionist.yaml`  
Simulations: `python scripts/retell_simulations.py` (uses the same API key; may incur Retell usage).

## Post-call analysis (required for intent / urgency)

On the Retell agent → **Post-Call Analysis**, include enums from
`config/retell/analysis-schema/call-outcome.json`:

- `intent` (enum)
- `urgency` (enum)
- `outcome` (enum)
- `booked` (boolean)

Plus contact fields (`first_name`, `last_name`, `email`, `phone`, `address`).

`call_analyzed` webhooks include `call.call_analysis`. The API persists summary, intent,
urgency, outcome, and transcript (never recording URLs). Call detail fetches a short-lived
recording link from Retell when available.
