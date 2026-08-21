import type { PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: PageServerLoad = async ({ parent, locals }) => {
  const { organization } = await parent();
  if (!organization?.id || !locals.session?.access_token) {
    return { settings: null, loadError: 'Sign in required' };
  }
  const res = await apiFetch(
    `/api/v1/organizations/${organization.id}/settings`,
    locals.session.access_token
  );
  if (!res.ok) {
    return { settings: null, loadError: `Could not load settings (${res.status})` };
  }
  return { settings: await res.json(), loadError: null };
};
