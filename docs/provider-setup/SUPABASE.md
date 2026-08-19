# Supabase setup

1. Create a project.  
2. `supabase db push` using `supabase/migrations`.  
3. Auth: email/password, confirmations, recovery.  
4. Copy URL, anon key (web), service role (API only), JWT secret (API).  
5. Never put the service role key in SvelteKit or `PUBLIC_*` variables.
