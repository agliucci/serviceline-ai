import { redirect } from '@sveltejs/kit';
import type { LayoutServerLoad } from './$types';
import { apiFetch } from '$lib/api.server';

export const load: LayoutServerLoad = async ({ locals, url }) => {
  if (!locals.session?.access_token || !locals.user) {
    throw redirect(303, '/signin');
  }

  const token = locals.session.access_token;
  const path = url.pathname;
  let bootstrap = await apiFetch('/api/v1/onboarding/bootstrap', token, { method: 'POST' });
  if (!bootstrap.ok) {
    const hint =
      bootstrap.status === 401
        ? 'Your login token was rejected by the API. Stop the app (Ctrl+C), run: unset SUPABASE_URL SUPABASE_ANON_KEY SUPABASE_JWT_SECRET, then make dev again.'
        : `Could not reach the API (${bootstrap.status}). Is make dev still running?`;
    return {
      userEmail: locals.user.email ?? null,
      organization: null,
      onboardingCompleted: false,
      apiError: hint
    };
  }

  const boot = await bootstrap.json();
  const onboarding = await apiFetch('/api/v1/onboarding', token);
  const onboardingData = onboarding.ok ? await onboarding.json() : null;
  const onboardingCompleted = Boolean(
    onboardingData?.onboarding_completed ?? boot.onboarding_completed
  );

  const onOnboarding = path === '/app/onboarding' || path.startsWith('/app/onboarding/');
  if (!onboardingCompleted && !onOnboarding) {
    throw redirect(303, '/app/onboarding');
  }
  if (onboardingCompleted && onOnboarding) {
    throw redirect(303, '/app');
  }

  return {
    userEmail: locals.user.email ?? null,
    organization: {
      id: boot.organization_id as string,
      name: (onboardingData?.organization_name ?? boot.name) as string,
      step: (onboardingData?.step ?? boot.step ?? 1) as number,
      status: (onboardingData?.status ?? 'incomplete') as string
    },
    onboardingCompleted,
    apiError: null as string | null
  };
};
