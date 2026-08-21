import { fail } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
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
  return { agent: await res.json(), loadError: null, organizationId: organization.id };
};

export const actions: Actions = {
  connection: async ({ request, locals, parent }) => {
    const { organization } = await parent();
    if (!organization?.id || !locals.session?.access_token) {
      return fail(401, { message: 'Sign in again.' });
    }
    const form = await request.formData();
    const body = {
      answer_mode: String(form.get('answer_mode') || ''),
      provider: String(form.get('provider') || ''),
      business_e164: String(form.get('business_e164') || ''),
      preferred_area_code: String(form.get('preferred_area_code') || ''),
      forwarding_confirmed: form.get('forwarding_confirmed') === 'on'
    };
    const res = await apiFetch(
      `/api/v1/organizations/${organization.id}/agent/connection`,
      locals.session.access_token,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      }
    );
    const payload = await res.json().catch(() => ({}));
    if (!res.ok) {
      return fail(res.status, {
        message: payload.detail || payload.message || 'Could not save connection settings'
      });
    }
    return { ok: true, message: 'Connection settings saved.' };
  }
};
