import { fail, redirect } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { createSupabaseServerClient, supabaseConfigured } from '$lib/supabase.server';
import { safeNext } from '$lib/safeNext';

export const load: PageServerLoad = async ({ locals, url }) => {
  const next = safeNext(url.searchParams.get('next'));
  if (locals.session) {
    throw redirect(303, next);
  }
  return { authReady: supabaseConfigured(), next };
};

export const actions: Actions = {
  default: async ({ request, cookies, url }) => {
    if (!supabaseConfigured()) {
      return fail(503, {
        message:
          'Sign-up is not set up yet. Set SUPABASE_URL to https://YOUR_PROJECT.supabase.co and paste the anon key in .env, then restart make dev.'
      });
    }

    const form = await request.formData();
    const email = String(form.get('email') ?? '').trim();
    const password = String(form.get('password') ?? '');
    const next = safeNext(String(form.get('next') || url.searchParams.get('next') || '/app/onboarding'));
    if (!email || password.length < 12) {
      return fail(400, {
        message: 'Use a valid email and a password of at least 12 characters.',
        email,
        next
      });
    }

    const supabase = createSupabaseServerClient(cookies);
    const webUrl = process.env.PUBLIC_WEB_URL ?? 'http://localhost:5173';
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: {
        emailRedirectTo: `${webUrl}/auth/callback?next=${encodeURIComponent(next)}`
      }
    });
    if (error) {
      return fail(400, { message: error.message, email, next });
    }
    // Confirm-email-off / auto-session: go straight to invite (or app).
    if (data.session) {
      throw redirect(303, next);
    }
    return {
      ok: true,
      next,
      message: 'Check your email for a verification link, then you will join the team.'
    };
  }
};
