# Railway staging and production

Do **not** deploy production or purchase paid plugins without explicit permission.

## Services

| Railway service | Image | Start | Health |
| --- | --- | --- | --- |
| api | `apps/api/Dockerfile` | `PROCESS_ROLE=api` uvicorn | `/health/ready` |
| worker | same image | `PROCESS_ROLE=worker` dramatiq | process alive |
| web | `apps/web/Dockerfile` | `node build/index.js` | `/` |
| redis | Railway Redis | n/a | PING |

Postgres is **Supabase**, not Railway Postgres, so Auth and RLS stay aligned.

## Release

1. `alembic upgrade head` as a one-off release step before shifting API traffic.
2. Deploy worker then API then web.
3. Production deploy only from a protected branch / manual Railway promotion. CI does not auto-deploy production.

## Rollback

- App: redeploy previous Railway deployment.
- Agent: restore `voice_agents.previous_version_id` via publish workflow.
- DB: restore Supabase PITR backup; do not `alembic downgrade` the initial schema.

## Env

Copy `.env.example`. Staging uses Stripe test keys. Production requires real secrets and `APP_ENV=production` (`DEMO_MODE` must be false).
