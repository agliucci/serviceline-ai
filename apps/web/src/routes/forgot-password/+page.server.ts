import { fail } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { createSupabaseServerClient, supabaseConfigured } from '$lib/supabase.server';

export const load: PageServerLoad = async () => {
  return { authReady: supabaseConfigured() };
};

export const actions: Actions = {
  default: async ({ request, cookies }) => {
    if (!supabaseConfigured()) {
      return fail(503, {
        message:
          'Password reset is not set up yet. Fix SUPABASE_URL and keys in .env, then restart make dev.'
      });
    }

    const form = await request.formData();
    const email = String(form.get('email') ?? '').trim();
    if (!email) {
      return fail(400, { message: 'Email is required.', email });
    }

    const supabase = createSupabaseServerClient(cookies);
    const webUrl = process.env.PUBLIC_WEB_URL ?? 'http://localhost:5173';
    const { error } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo: `${webUrl}/auth/callback?next=/signin`
    });
    if (error) {
      return fail(400, { message: error.message, email });
    }
    return {
      ok: true,
      message: 'If that email exists, a reset link is on the way.'
    };
  }
};
