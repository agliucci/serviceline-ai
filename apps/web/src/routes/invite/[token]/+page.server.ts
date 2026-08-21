import { redirect } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';
import { fail } from '@sveltejs/kit';

export const load: PageServerLoad = async ({ params, locals }) => {
  if (!locals.session?.access_token) {
    // New teammates usually need an account first; keep invite as next destination.
    throw redirect(303, `/signup?next=${encodeURIComponent(`/invite/${params.token}`)}`);
  }
  return { token: params.token, email: locals.user?.email ?? null };
};

export const actions: Actions = {
  accept: async ({ params, locals }) => {
    if (!locals.session?.access_token) {
      return fail(400, { message: 'Sign in again.' });
    }
    const res = await apiFetch(
      `/api/v1/invitations/${params.token}/accept`,
      locals.session.access_token,
      { method: 'POST' }
    );
    if (!res.ok) {
      let message = `Could not accept invite (${res.status}).`;
      try {
        const err = await res.json();
        if (typeof err?.detail === 'string') message = err.detail;
      } catch {
        /* keep */
      }
      return fail(400, { message });
    }
    throw redirect(303, '/app');
  }
};
