# API overview

FastAPI app in `apps/api`.

- `GET /health/live` `/health/ready`
- `/api/v1/voice/tools/*` Retell custom tools (signature + call mapping)
- `/api/v1/webhooks/retell/inbound` `/api/v1/webhooks/retell`
- `/api/v1/organizations` membership invitations last-owner rules
- `/api/v1/organizations/{id}/calls|leads|appointments|overview`
- `/api/v1/platform/organizations` allowlist only

Auth: `Authorization: Bearer` Supabase JWT. Cross-tenant IDs return 404.
