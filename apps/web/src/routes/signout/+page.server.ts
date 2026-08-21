import { redirect } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { createSupabaseServerClient } from '$lib/supabase.server';

export const load: PageServerLoad = async ({ cookies }) => {
  const supabase = createSupabaseServerClient(cookies);
  await supabase.auth.signOut();
  throw redirect(303, '/signin');
};

export const actions: Actions = {
  default: async ({ cookies }) => {
    const supabase = createSupabaseServerClient(cookies);
    await supabase.auth.signOut();
    throw redirect(303, '/signin');
  }
};
