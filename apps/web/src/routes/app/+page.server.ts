import type { PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: PageServerLoad = async ({ parent, locals }) => {
  const { organization } = await parent();
  const empty = {
    cards: [
      { label: 'Calls', value: '0' },
      { label: 'Answered', value: '0' },
      { label: 'Leads', value: '0' },
      { label: 'Bookings', value: '0' },
      { label: 'Transfers', value: '0' },
      { label: 'Call minutes', value: '0' }
    ],
    loadError: null as string | null
  };
  if (!organization?.id || !locals.session?.access_token) {
    return { ...empty, loadError: 'Sign in required' };
  }
  const res = await apiFetch(
    `/api/v1/organizations/${organization.id}/overview`,
    locals.session.access_token
  );
  if (!res.ok) {
    return { ...empty, loadError: `Could not load overview (${res.status})` };
  }
  const data = await res.json();
  return {
    loadError: null,
    cards: [
      { label: 'Calls', value: String(data.calls_total ?? 0) },
      { label: 'Answered', value: String(data.calls_answered ?? 0) },
      { label: 'Leads', value: String(data.qualified_leads ?? 0) },
      { label: 'Bookings', value: String(data.appointments_booked ?? 0) },
      { label: 'Transfers', value: String(data.transfers ?? 0) },
      { label: 'Call minutes', value: String(data.total_call_minutes ?? 0) }
    ]
  };
};
