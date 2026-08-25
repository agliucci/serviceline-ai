import { fail, redirect } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: PageServerLoad = async ({ locals, parent, url }) => {
  const layout = await parent();
  const checkout = url.searchParams.get('checkout');
  const checkoutSessionId = url.searchParams.get('session_id');
  const checkoutMeta = {
    checkoutSuccess: checkout === 'success',
    checkoutSessionId: checkoutSessionId || null
  };
  if (!locals.session?.access_token) {
    return { ...layout, onboarding: null, ...checkoutMeta };
  }
  const res = await apiFetch('/api/v1/onboarding', locals.session.access_token);
  if (!res.ok) {
    return {
      ...layout,
      onboarding: null,
      loadError: `Failed to load onboarding (${res.status})`,
      ...checkoutMeta
    };
  }
  const onboarding = await res.json();
  if (onboarding.onboarding_completed) {
    throw redirect(303, '/app');
  }
  let flash: { ok: boolean; message: string } | null = null;
  if (checkout === 'success') {
    flash = {
      ok: true,
      message: 'Trial started. We’re provisioning your ServiceLine number — continue when it appears.'
    };
  } else if (checkout === 'cancel') {
    flash = { ok: false, message: 'Checkout canceled. Start your trial to continue setup.' };
  }
  return {
    ...layout,
    onboarding,
    loadError: null,
    flash,
    ...checkoutMeta
  };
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
      const body = await res.json().catch(() => ({}));
      const detail = body.detail || (await res.text().catch(() => '')) || 'Save failed.';
      return fail(res.status, {
        message: typeof detail === 'string' ? detail.slice(0, 300) : 'Save failed.'
      });
    }
    const body = await res.json();
    if (body.onboarding_completed) {
      throw redirect(303, '/app');
    }
    return {
      ok: true,
      step: body.step as number,
      status: body.status as string,
      onboarding_completed: Boolean(body.onboarding_completed)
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
  },

  checkout: async ({ request, locals }) => {
    if (!locals.session?.access_token) {
      return fail(401, { message: 'Sign in again.' });
    }
    const form = await request.formData();
    const plan = String(form.get('plan') || 'base');
    // Persist plan choice first
    await apiFetch('/api/v1/onboarding', locals.session.access_token, {
      method: 'PUT',
      body: JSON.stringify({
        step: 4,
        data: { planned_plan: plan },
        advance: false
      })
    });
    const res = await apiFetch('/api/v1/billing/checkout', locals.session.access_token, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ plan, return_context: 'onboarding' })
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      return fail(res.status, {
        message: body.detail || body.message || 'Could not start Checkout'
      });
    }
    if (!body.checkout_url) {
      return fail(500, { message: 'Checkout URL missing' });
    }
    throw redirect(303, body.checkout_url);
  }
};
