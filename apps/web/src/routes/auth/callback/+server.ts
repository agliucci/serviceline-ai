import { redirect } from '@sveltejs/kit';
import type { RequestHandler } from './$types';
import { createSupabaseServerClient, supabaseConfigured } from '$lib/supabase.server';
import { safeNext } from '$lib/safeNext';

export const GET: RequestHandler = async ({ url, cookies }) => {
  if (!supabaseConfigured()) {
    throw redirect(303, '/signin');
  }

  const code = url.searchParams.get('code');
  const next = safeNext(url.searchParams.get('next'));
  if (code) {
    const supabase = createSupabaseServerClient(cookies);
    await supabase.auth.exchangeCodeForSession(code);
  }
  throw redirect(303, next);
};
