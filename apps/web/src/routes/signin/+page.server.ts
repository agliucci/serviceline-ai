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
  login: async ({ request, cookies }) => {
    if (!supabaseConfigured()) {
      return fail(503, {
        message:
          'Sign-in is not set up yet. Add your Supabase project URL and anon key to the root .env file, then restart make dev.'
      });
    }

    const form = await request.formData();
    const email = String(form.get('email') ?? '').trim();
    const password = String(form.get('password') ?? '');
    if (!email || !password) {
      return fail(400, { message: 'Email and password are required.', email });
    }

    const supabase = createSupabaseServerClient(cookies);
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) {
      return fail(400, { message: error.message, email });
    }
    throw redirect(303, '/app');
  }
};
