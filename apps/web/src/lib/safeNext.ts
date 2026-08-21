/** Only allow same-origin relative redirects. */
export function safeNext(raw: string | null | undefined, fallback = '/app/onboarding'): string {
  if (!raw || !raw.startsWith('/') || raw.startsWith('//')) return fallback;
  return raw;
}
