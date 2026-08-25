import { fail, redirect } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: PageServerLoad = async ({ locals, url }) => {
  const checkout = url.searchParams.get('checkout');
  const checkoutSessionId = url.searchParams.get('session_id');
  const checkoutMeta = {
    checkoutSuccess: checkout === 'success',
    checkoutSessionId: checkoutSessionId || null
  };
  if (!locals.session?.access_token) {
    return { billing: null, loadError: 'Sign in required', flash: null, ...checkoutMeta };
  }
  const res = await apiFetch('/api/v1/billing/status', locals.session.access_token);
  if (!res.ok) {
    return {
      billing: null,
      loadError: `Could not load billing (${res.status})`,
      flash: null,
      ...checkoutMeta
    };
  }
  let flash: { ok: boolean; message: string } | null = null;
  if (checkout === 'success') {
    flash = { ok: true, message: 'Checkout completed. Status updates when Stripe webhooks arrive.' };
  } else if (checkout === 'cancel') {
    flash = { ok: false, message: 'Checkout canceled.' };
  }
  return {
    billing: await res.json(),
    loadError: null,
    flash,
    ...checkoutMeta
  };
};

export const actions: Actions = {
  checkout: async ({ locals, request }) => {
    if (!locals.session?.access_token) {
      return fail(401, { message: 'Sign in again.' });
    }
    const formData = await request.formData();
    const plan = String(formData.get('plan') || 'base');
    const res = await apiFetch('/api/v1/billing/checkout', locals.session.access_token, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ plan })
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
  },
  portal: async ({ locals }) => {
    if (!locals.session?.access_token) {
      return fail(401, { message: 'Sign in again.' });
    }
    const res = await apiFetch('/api/v1/billing/portal', locals.session.access_token, {
      method: 'POST'
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      return fail(res.status, {
        message: body.detail || body.message || 'Could not open Customer Portal'
      });
    }
    if (!body.portal_url) {
      return fail(500, { message: 'Portal URL missing' });
    }
    throw redirect(303, body.portal_url);
  }
};
