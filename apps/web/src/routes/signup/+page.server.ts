import { fail, redirect } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { createSupabaseServerClient, supabaseConfigured } from '$lib/supabase.server';

export const load: PageServerLoad = async ({ locals }) => {
  if (locals.session) {
    throw redirect(303, '/app');
  }
  return { authReady: supabaseConfigured() };
};

export const actions: Actions = {
  default: async ({ request, cookies }) => {
    if (!supabaseConfigured()) {
      return fail(503, {
        message:
          'Sign-up is not set up yet. Set SUPABASE_URL to https://YOUR_PROJECT.supabase.co and paste the anon key in .env, then restart make dev.'
      });
    }

    const form = await request.formData();
    const email = String(form.get('email') ?? '').trim();
    const password = String(form.get('password') ?? '');
    if (!email || password.length < 12) {
      return fail(400, {
        message: 'Use a valid email and a password of at least 12 characters.',
        email
      });
    }

    const supabase = createSupabaseServerClient(cookies);
    const webUrl = process.env.PUBLIC_WEB_URL ?? 'http://localhost:5173';
    const { error } = await supabase.auth.signUp({
      email,
      password,
      options: { emailRedirectTo: `${webUrl}/auth/callback` }
    });
    if (error) {
      return fail(400, { message: error.message, email });
    }
    return {
      ok: true,
      message: 'Check your email for a verification link before signing in.'
    };
  }
};
