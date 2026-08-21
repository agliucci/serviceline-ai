import { fail } from '@sveltejs/kit';
import type { Actions, PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: PageServerLoad = async ({ parent, locals }) => {
  const { organization } = await parent();
  if (!organization?.id || !locals.session?.access_token) {
    return { items: [], invites: [], loadError: 'Sign in required', organizationId: null };
  }
  const token = locals.session.access_token;
  const [membersRes, invitesRes] = await Promise.all([
    apiFetch(`/api/v1/organizations/${organization.id}/members`, token),
    apiFetch(`/api/v1/organizations/${organization.id}/invitations`, token)
  ]);
  if (!membersRes.ok) {
    return {
      items: [],
      invites: [],
      loadError: `Could not load team (${membersRes.status})`,
      organizationId: organization.id
    };
  }
  const members = await membersRes.json();
  const invites = invitesRes.ok ? await invitesRes.json() : { items: [] };
  return {
    items: members.items ?? [],
    invites: invites.items ?? [],
    loadError: null,
    organizationId: organization.id,
    canInvite: true
  };
};

export const actions: Actions = {
  invite: async ({ request, locals }) => {
    if (!locals.session?.access_token) {
      return fail(400, { ok: false, message: 'Sign in again.' });
    }
    const form = await request.formData();
    const organizationId = String(form.get('organization_id') || '').trim();
    const email = String(form.get('email') || '').trim();
    const role = String(form.get('role') || 'dispatcher').trim();
    if (!organizationId || !email) {
      return fail(400, { ok: false, message: 'Email is required.' });
    }
    const res = await apiFetch(
      `/api/v1/organizations/${organizationId}/invitations`,
      locals.session.access_token,
      { method: 'POST', body: JSON.stringify({ email, role }) }
    );
    if (!res.ok) {
      let message = `Invite failed (${res.status}).`;
      try {
        const err = await res.json();
        if (typeof err?.detail === 'string') message = err.detail;
      } catch {
        /* keep */
      }
      return fail(400, { ok: false, message });
    }
    const body = await res.json();
    const emailed = body.email_sent === true;
    return {
      ok: true,
      message: emailed
        ? `Invite emailed to ${body.email}.`
        : `Invite created for ${body.email}. Copy the link below and send it to them.`,
      invite_url: body.invite_url as string
    };
  }
};
