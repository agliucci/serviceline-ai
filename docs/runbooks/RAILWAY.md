# Railway staging and production

Do **not** deploy production or purchase paid plugins without explicit permission.

## Services

| Railway service | Root / image | Start | Health |
| --- | --- | --- | --- |
| `api` | GitHub repo · root `apps/api` | `PROCESS_ROLE=api` (uvicorn) | `/health/ready` |
| `worker` | same image as `api` | `PROCESS_ROLE=worker` (dramatiq) | process alive |
| `web` | GitHub repo · root `apps/web` | `node build/index.js` | `/` |
| `redis` | Railway Redis plugin | n/a | PING |

Postgres is **Supabase** (shared or a dedicated staging project), not Railway Postgres, so Auth and RLS stay aligned.

## Staging bootstrap (CLI)

Prereqs: `brew install railway`, GitHub repo connected, Supabase project reachable from Railway.

```bash
railway login
railway init                    # project name: serviceline-ai-staging
railway environment new staging # optional if you keep production empty
railway add --database redis

# Empty services, then connect each to the GitHub monorepo with the right root:
#   api    → apps/api  · PROCESS_ROLE=api
#   worker → apps/api  · PROCESS_ROLE=worker
#   web    → apps/web
```

Generate public domains:

```bash
railway domain -s api
railway domain -s web
```

Then set `PUBLIC_API_URL`, `PUBLIC_WEB_URL`, `ALLOWED_ORIGINS`, `JOBBER_REDIRECT_URI`,
`ORIGIN`, and Retell webhook/tool base URLs to those HTTPS hosts.

Load secrets from a local staging env file (never commit it):

```bash
# Example — set per service
railway variables --service api --set "APP_ENV=staging"
railway variables --service api --set "DEMO_MODE=false"
# …or use scripts/railway_set_staging_env.sh after filling staging.env
```

Release order:

1. Apply migrations against the staging DB (`alembic upgrade head` one-off / local with staging `DATABASE_URL`).
2. Deploy `redis` → `worker` → `api` → `web`.
3. Point Retell agent webhook + tool URLs at the staging API domain.
4. Smoke: `/health/ready`, sign-in on web, one test call.

## Env checklist (staging)

Required for boot:

- `APP_ENV=staging`
- `DEMO_MODE=false`
- `ALLOW_DEMO_SEED=false`
- `CREDENTIAL_ENCRYPTION_KEY` (real secret, not `replace-…`)
- `DATABASE_URL` / `DATABASE_URL_SYNC` (Supabase pooler or direct; async URL uses `postgresql+asyncpg://`)
- `REDIS_URL` (Railway Redis reference `${{Redis.REDIS_URL}}` or equivalent)
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`
- `PUBLIC_API_URL`, `PUBLIC_WEB_URL`, `ALLOWED_ORIGINS`, web `ORIGIN` / `PUBLIC_SUPABASE_*`

Providers (test keys OK):

- Retell, Cal.com, Jobber OAuth (redirect must be HTTPS staging API), Stripe test, Resend optional

## Release / rollback

1. `alembic upgrade head` before shifting API traffic.
2. Deploy worker then API then web.
3. Production deploy only from a protected branch / manual Railway promotion. CI does not auto-deploy production.

- App: redeploy previous Railway deployment.
- Agent: restore `voice_agents.previous_version_id` via publish workflow.
- DB: restore Supabase PITR backup; do not `alembic downgrade` the initial schema.

## Cost note

Staging burns Railway compute while running. Pause unused services when idle.
