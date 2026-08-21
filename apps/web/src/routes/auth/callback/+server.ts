import { redirect } from '@sveltejs/kit';
import type { RequestHandler } from './$types';
import { createSupabaseServerClient, supabaseConfigured } from '$lib/supabase.server';

export const GET: RequestHandler = async ({ url, cookies }) => {
  if (!supabaseConfigured()) {
    throw redirect(303, '/signin');
  }

  const code = url.searchParams.get('code');
  const next = url.searchParams.get('next') ?? '/app';
  if (code) {
    const supabase = createSupabaseServerClient(cookies);
    await supabase.auth.exchangeCodeForSession(code);
  }
  throw redirect(303, next.startsWith('/') ? next : '/app');
};
