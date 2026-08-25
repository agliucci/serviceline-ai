import type { Handle } from '@sveltejs/kit';
import { dev } from '$app/environment';
import { createSupabaseServerClient, supabaseConfigured } from '$lib/supabase.server';

export const handle: Handle = async ({ event, resolve }) => {
  event.locals.session = null;
  event.locals.user = null;

  if (supabaseConfigured()) {
    try {
      const supabase = createSupabaseServerClient(event.cookies);
      const { data } = await supabase.auth.getUser();
      event.locals.user = data.user;
      if (data.user) {
        const { data: sessionData } = await supabase.auth.getSession();
        event.locals.session = sessionData.session;
      }
    } catch {
      // Never take down marketing pages if auth/cookie refresh fails (common via tunnels).
      event.locals.session = null;
      event.locals.user = null;
    }
  }

  const response = await resolve(event, {
    filterSerializedResponseHeaders: (name) => name === 'content-type'
  });
  response.headers.set('X-Content-Type-Options', 'nosniff');
  response.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin');
  response.headers.set('X-Frame-Options', 'DENY');

  // SvelteKit bootstraps with a small inline script. Blocking it leaves a static page.
  const scriptSrc = dev
    ? "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://www.googletagmanager.com https://www.google-analytics.com"
    : "script-src 'self' 'unsafe-inline' https://www.googletagmanager.com https://www.google-analytics.com";
  const connectSrc = dev
    ? [
        "connect-src 'self'",
        'https://*.supabase.co',
        'https://*.lhr.life',
        'wss://*.lhr.life',
        'http://localhost:*',
        'ws://localhost:*',
        'wss://localhost:*',
        'https://www.googletagmanager.com',
        'https://www.google-analytics.com',
        'https://*.google-analytics.com',
        'https://analytics.google.com',
        'https://*.analytics.google.com'
      ].join(' ')
    : [
        "connect-src 'self'",
        'https://*.supabase.co',
        'https://*.retellai.com',
        'https://www.googletagmanager.com',
        'https://www.google-analytics.com',
        'https://*.google-analytics.com',
        'https://analytics.google.com',
        'https://*.analytics.google.com'
      ].join(' ');

  response.headers.set(
    'Content-Security-Policy',
    [
      "default-src 'self'",
      "img-src 'self' data: blob: https://www.google-analytics.com https://www.googletagmanager.com",
      "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
      "font-src 'self' https://fonts.gstatic.com",
      scriptSrc,
      connectSrc
    ].join('; ')
  );
  return response;
};
