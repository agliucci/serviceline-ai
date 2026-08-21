import { redirect } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

/** For HVAC content lives on the homepage; keep URL as a soft redirect. */
export const load: PageServerLoad = () => {
  throw redirect(302, '/');
};
