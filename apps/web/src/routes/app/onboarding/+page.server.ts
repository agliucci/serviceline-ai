import { fail } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: PageServerLoad = async ({ locals, parent }) => {
  const layout = await parent();
  if (!locals.session?.access_token) {
    return { ...layout, onboarding: null };
  }
  const res = await apiFetch('/api/v1/onboarding', locals.session.access_token);
  if (!res.ok) {
    return {
      ...layout,
      onboarding: null,
      loadError: `Failed to load onboarding (${res.status})`
    };
  }
  const onboarding = await res.json();
  return { ...layout, onboarding, loadError: null };
};

export const actions: Actions = {
  save: async ({ request, locals }) => {
    if (!locals.session?.access_token) {
      return fail(401, { message: 'Sign in again.' });
    }
    const form = await request.formData();
    const step = Number(form.get('step') || 1);
    const advance = form.get('advance') === '1';
    const raw = String(form.get('payload') || '{}');
    let data: Record<string, unknown>;
    try {
      data = JSON.parse(raw) as Record<string, unknown>;
    } catch {
      return fail(400, { message: 'Invalid form data.' });
    }

    const res = await apiFetch('/api/v1/onboarding', locals.session.access_token, {
      method: 'PUT',
      body: JSON.stringify({ step, data, advance })
    });
    if (!res.ok) {
      const detail = await res.text();
      return fail(res.status, { message: detail.slice(0, 300) || 'Save failed.' });
    }
    const body = await res.json();
    return {
      ok: true,
      step: body.step as number,
      status: body.status as string,
      organization_name: body.organization_name as string | undefined
    };
  },

  goto: async ({ request, locals }) => {
    if (!locals.session?.access_token) {
      return fail(401, { message: 'Sign in again.' });
    }
    const form = await request.formData();
    const step = Number(form.get('step') || 1);
    const res = await apiFetch('/api/v1/onboarding', locals.session.access_token, {
      method: 'PUT',
      body: JSON.stringify({ step, data: {}, advance: false })
    });
    if (!res.ok) {
      return fail(res.status, { message: 'Could not change step.' });
    }
    return { ok: true, step };
  }
};
