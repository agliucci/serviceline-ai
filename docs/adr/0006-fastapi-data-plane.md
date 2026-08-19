# ADR-0006: FastAPI is the privileged data plane

- Status: Accepted
- Date: 2026-08-18

SvelteKit authenticates via Supabase Auth cookies, then calls FastAPI with the user access token. FastAPI verifies the JWT, loads membership, and talks to Postgres. The Supabase **service role key** is never sent to the browser and is not used by SvelteKit server loaders for tenant data. RLS remains enabled as a second boundary for any direct PostgREST access.
