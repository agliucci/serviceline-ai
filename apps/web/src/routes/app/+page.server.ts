import type { PageServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: PageServerLoad = async ({ parent, locals }) => {
  const { organization } = await parent();
  const empty = {
    cards: [
      { label: 'Total calls', value: '0' },
      { label: 'Answered', value: '0' },
      { label: 'Leads', value: '0' },
      { label: 'Appointments booked', value: '0' },
      { label: 'Transfers', value: '0' },
      { label: 'Failed calls', value: '0' },
      { label: 'Call minutes', value: '0' },
      { label: 'Estimated revenue', value: 'Not tracked yet' }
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
      { label: 'Total calls', value: String(data.calls_total ?? 0) },
      { label: 'Answered', value: String(data.calls_answered ?? 0) },
      { label: 'Leads', value: String(data.qualified_leads ?? 0) },
      { label: 'Appointments booked', value: String(data.appointments_booked ?? 0) },
      { label: 'Transfers', value: String(data.transfers ?? 0) },
      { label: 'Failed calls', value: String(data.failed_calls ?? 0) },
      { label: 'Call minutes', value: String(data.total_call_minutes ?? 0) },
      {
        label: 'Estimated revenue',
        value:
          data.estimated_captured_revenue == null
            ? 'Not tracked yet'
            : String(data.estimated_captured_revenue)
      }
    ]
  };
};
