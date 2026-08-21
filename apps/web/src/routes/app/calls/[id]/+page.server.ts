import type { PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';
import { error } from '@sveltejs/kit';

export const load: PageServerLoad = async ({ parent, locals, params }) => {
  const { organization } = await parent();
  if (!organization?.id || !locals.session?.access_token) {
    throw error(401, 'Sign in required');
  }
  const res = await apiFetch(
    `/api/v1/organizations/${organization.id}/calls/${params.id}`,
    locals.session.access_token
  );
  if (res.status === 404) throw error(404, 'Call not found');
  if (!res.ok) throw error(res.status, 'Could not load call');
  return { call: await res.json() };
};
