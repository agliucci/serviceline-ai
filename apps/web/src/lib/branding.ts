import { env } from '$env/dynamic/public';

function isPlaceholder(value: string) {
  const v = value.toLowerCase();
  return !value || v.includes('example.com') || v.includes('placeholder') || v.includes('example operator');
}

function isHttpUrl(value: string) {
  try {
    const u = new URL(value);
    return u.protocol === 'http:' || u.protocol === 'https:';
  } catch {
    return false;
  }
}

function readPublic(name: keyof typeof env, fallback = ''): string {
  const value = env[name];
  return typeof value === 'string' ? value : fallback;
}

/** Runtime public config — use getters so Railway PUBLIC_* vars apply without rebuild bake-in. */
export const branding = {
  get productName() {
    return readPublic('PUBLIC_PRODUCT_NAME', 'ServiceLine AI') || 'ServiceLine AI';
  },
  get tagline() {
    return (
      readPublic('PUBLIC_TAGLINE') ||
      'The AI receptionist built for HVAC service companies.'
    );
  },
  /** Empty when unset or still a launch placeholder — do not render on public pages. */
  get supportEmail() {
    const raw = readPublic('PUBLIC_SUPPORT_EMAIL');
    return isPlaceholder(raw) ? '' : raw;
  },
  get legalEntity() {
    const raw = readPublic('PUBLIC_LEGAL_ENTITY');
    return isPlaceholder(raw) ? 'ServiceLine AI' : raw;
  },
  /** Sales / founder walkthrough calendar. Empty until PUBLIC_BOOKING_URL is set. */
  get bookingUrl() {
    const raw = readPublic('PUBLIC_BOOKING_URL').trim();
    return isHttpUrl(raw) ? raw : '';
  }
};
