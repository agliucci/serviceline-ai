import type { PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: PageServerLoad = async ({ parent, locals }) => {
  const { organization } = await parent();
  if (!organization?.id || !locals.session?.access_token) {
    return { agent: null, loadError: 'Sign in required' };
  }
  const res = await apiFetch(
    `/api/v1/organizations/${organization.id}/agent`,
    locals.session.access_token
  );
  if (!res.ok) {
    return { agent: null, loadError: `Could not load agent (${res.status})` };
  }
  return { agent: await res.json(), loadError: null };
};
