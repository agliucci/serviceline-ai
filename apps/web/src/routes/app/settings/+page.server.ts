import { fail } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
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
  return { settings: await res.json(), loadError: null, organizationId: organization.id };
};

export const actions: Actions = {
  save: async ({ request, locals }) => {
    if (!locals.session?.access_token) {
      return fail(400, { ok: false, message: 'Sign in again.' });
    }
    const form = await request.formData();
    const organizationId = String(form.get('organization_id') || '').trim();
    if (!organizationId) {
      return fail(400, { ok: false, message: 'Missing organization.' });
    }
    const body = {
      name: String(form.get('name') || '').trim(),
      time_zone: String(form.get('time_zone') || '').trim(),
      public_phone: String(form.get('public_phone') || '').trim() || null,
      email: String(form.get('email') || '').trim() || null,
      website: String(form.get('website') || '').trim() || null
    };
    if (!body.name || !body.time_zone) {
      return fail(400, { ok: false, message: 'Company name and time zone are required.' });
    }
    try {
      const res = await apiFetch(
        `/api/v1/organizations/${organizationId}/settings`,
        locals.session.access_token,
        { method: 'PUT', body: JSON.stringify(body) }
      );
      if (!res.ok) {
        let message = `Could not save settings (${res.status}).`;
        try {
          const err = await res.json();
          if (typeof err?.detail === 'string') message = err.detail;
        } catch {
          /* keep status message */
        }
        return fail(400, { ok: false, message });
      }
      const settings = await res.json();
      return { ok: true, message: 'Settings saved.', settings };
    } catch (e) {
      return fail(400, {
        ok: false,
        message: e instanceof Error ? e.message : 'Could not reach the API.'
      });
    }
  }
};
