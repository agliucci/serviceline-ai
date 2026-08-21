import { createServerClient } from '@supabase/ssr';
import { config as loadDotenv } from 'dotenv';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { Cookies } from '@sveltejs/kit';

// Load monorepo root .env and let file values win over stale shell exports.
const repoRoot = resolve(fileURLToPath(new URL('.', import.meta.url)), '../../../..');
loadDotenv({ path: resolve(repoRoot, '.env'), override: true });

function supabaseUrl(): string {
  return (process.env.SUPABASE_URL || process.env.PUBLIC_SUPABASE_URL || '').trim();
}

function supabaseAnonKey(): string {
  return (process.env.SUPABASE_ANON_KEY || process.env.PUBLIC_SUPABASE_ANON_KEY || '').trim();
}

export function supabaseConfigured(): boolean {
  const url = supabaseUrl();
  const anon = supabaseAnonKey();
  if (!url || !anon) return false;
  if (anon === 'replace-me' || anon.includes('replace-me')) return false;
  if (url.includes('localhost:54321')) return false;
  if (!url.startsWith('https://')) return false;
  return true;
}

export function createSupabaseServerClient(cookies: Cookies) {
  const url = supabaseUrl();
  const anon = supabaseAnonKey();
  if (!supabaseConfigured()) {
    throw new Error('Supabase is not configured');
  }

  return createServerClient(url, anon, {
    cookies: {
      getAll: () => cookies.getAll(),
      setAll: (cookiesToSet: { name: string; value: string; options?: Record<string, unknown> }[]) => {
        for (const { name, value, options } of cookiesToSet) {
          cookies.set(name, value, { ...options, path: '/' });
        }
      }
    }
  });
}
