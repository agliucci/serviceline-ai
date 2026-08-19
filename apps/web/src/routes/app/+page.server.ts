import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async () => {
  return {
    cards: [
      { label: 'Calls today', value: '—' },
      { label: 'Answered', value: '—' },
      { label: 'Leads', value: '—' },
      { label: 'Appointments booked', value: '—' },
      { label: 'Transfers', value: '—' },
      { label: 'Failed calls', value: '—' },
      { label: 'Call minutes', value: '—' },
      { label: 'Estimated revenue', value: 'Not configured' }
    ]
  };
};
