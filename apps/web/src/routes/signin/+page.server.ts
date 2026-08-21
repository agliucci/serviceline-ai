import { fail, redirect } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { createSupabaseServerClient, supabaseConfigured } from '$lib/supabase.server';

function safeNext(raw: string | null): string {
  if (!raw || !raw.startsWith('/') || raw.startsWith('//')) return '/app';
  return raw;
}

export const load: PageServerLoad = async ({ locals, url }) => {
  const next = safeNext(url.searchParams.get('next'));
  if (locals.session) {
    throw redirect(303, next);
  }
  return { authReady: supabaseConfigured(), next };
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
    const next = safeNext(String(form.get('next') || '/app'));
    if (!email || !password) {
      return fail(400, { message: 'Email and password are required.', email, next });
    }

    const supabase = createSupabaseServerClient(cookies);
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) {
      return fail(400, { message: error.message, email, next });
    }
    throw redirect(303, next);
  }
};
