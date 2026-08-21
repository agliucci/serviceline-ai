import type { PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: PageServerLoad = async ({ parent, locals }) => {
  const { organization } = await parent();
  if (!organization?.id || !locals.session?.access_token) {
    return { items: [], loadError: 'Sign in required' };
  }
  const res = await apiFetch(
    `/api/v1/organizations/${organization.id}/appointments`,
    locals.session.access_token
  );
  if (!res.ok) {
    return { items: [], loadError: `Could not load appointments (${res.status})` };
  }
  const body = await res.json();
  return { items: body.items ?? [], loadError: null };
};
