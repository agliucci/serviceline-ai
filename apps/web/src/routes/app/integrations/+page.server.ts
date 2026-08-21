import { fail, redirect } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: PageServerLoad = async ({ locals, url }) => {
  if (!locals.session?.access_token) {
    return { status: null, loadError: 'Sign in required', jobberFlash: null };
  }
  const res = await apiFetch('/api/v1/integrations/status', locals.session.access_token);
  if (!res.ok) {
    return {
      status: null,
      loadError: `Could not load integrations (${res.status})`,
      jobberFlash: null
    };
  }
  const jobber = url.searchParams.get('jobber');
  const detail = url.searchParams.get('detail');
  let jobberFlash: { ok: boolean; message: string } | null = null;
  if (jobber === 'connected') {
    jobberFlash = { ok: true, message: 'Jobber connected.' };
  } else if (jobber === 'error') {
    jobberFlash = { ok: false, message: `Jobber connect failed (${detail || 'unknown'}).` };
  }
  return { status: await res.json(), loadError: null, jobberFlash };
};

export const actions: Actions = {
  testRetell: async ({ locals }) => {
    if (!locals.session?.access_token) {
      return fail(401, { message: 'Sign in again.' });
    }
    const res = await apiFetch('/api/v1/integrations/retell/test', locals.session.access_token, {
      method: 'POST'
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      return fail(res.status, { message: body.detail || body.message || 'Retell test failed' });
    }
    return { retellTest: body };
  },
  connectJobber: async ({ locals }) => {
    if (!locals.session?.access_token) {
      return fail(401, { message: 'Sign in again.' });
    }
    const res = await apiFetch('/api/v1/integrations/jobber/connect', locals.session.access_token, {
      method: 'POST'
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      return fail(res.status, {
        message: body.detail || body.message || 'Could not start Jobber connect'
      });
    }
    const authorizeUrl = body.authorize_url;
    if (!authorizeUrl || typeof authorizeUrl !== 'string') {
      return fail(500, { message: 'Jobber authorize URL missing' });
    }
    throw redirect(303, authorizeUrl);
  }
};
