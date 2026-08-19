# Retell setup

Docs consulted 18 August 2026: https://docs.retellai.com

1. Create a Retell account. Copy an API key **with the webhook badge** into `RETELL_API_KEY`.  
2. Do not purchase a number until the owner explicitly permits it (`RETELL_ALLOW_NUMBER_PURCHASE=false`).  
3. Set agent webhook to `https://<api>/api/v1/webhooks/retell`.  
4. Set number inbound webhook to `https://<api>/api/v1/webhooks/retell/inbound`.  
5. Custom tools POST to `/api/v1/voice/tools/<name>` with Retell signatures.  
6. Flow spec: `config/retell/flow-specification/receptionist.yaml`.  
7. Simulations: `python scripts/retell_simulations.py upload|run --conversation-flow-id ...`  
8. Versioning: draft → simulate → quality gate (95% + all critical) → publish → keep previous version.
