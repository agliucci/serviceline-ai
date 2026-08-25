/** Client-side GA4 helpers. Requires gtag from app.html (G-CSQRR8E9MN). */

declare global {
  interface Window {
    gtag?: (...args: unknown[]) => void;
    dataLayer?: unknown[];
  }
}

const PENDING_KEY = 'sl_ga4_checkout_pending';
const SENT_PREFIX = 'sl_ga4_sign_up_sent:';

function canUseStorage(): boolean {
  return typeof window !== 'undefined' && typeof window.localStorage !== 'undefined';
}

/** Mark that the user just returned from Stripe Checkout success. */
export function markStripeCheckoutReturn(sessionId?: string | null): void {
  if (!canUseStorage()) return;
  try {
    sessionStorage.setItem(PENDING_KEY, (sessionId || '').trim() || '1');
  } catch {
    /* private mode / blocked storage */
  }
}

function hasPendingCheckoutReturn(): boolean {
  if (!canUseStorage()) return false;
  try {
    return Boolean(sessionStorage.getItem(PENDING_KEY));
  } catch {
    return false;
  }
}

function clearPendingCheckoutReturn(): void {
  if (!canUseStorage()) return;
  try {
    sessionStorage.removeItem(PENDING_KEY);
  } catch {
    /* ignore */
  }
}

function alreadySent(organizationId: string): boolean {
  if (!canUseStorage()) return true;
  try {
    return localStorage.getItem(`${SENT_PREFIX}${organizationId}`) === '1';
  } catch {
    return true;
  }
}

function markSent(organizationId: string): void {
  if (!canUseStorage()) return;
  try {
    localStorage.setItem(`${SENT_PREFIX}${organizationId}`, '1');
  } catch {
    /* ignore */
  }
}

/**
 * Fire GA4 `sign_up` once after Stripe confirms trial/subscription (billing ready)
 * and only when returning from Checkout success — never on checkout start or casual visits.
 */
export function trackStripeSignUpOnce(opts: {
  organizationId: string;
  billingReady: boolean;
  plan?: string | null;
  sessionId?: string | null;
}): boolean {
  if (typeof window === 'undefined') return false;
  if (!opts.billingReady) return false;
  if (!opts.organizationId) return false;
  if (!hasPendingCheckoutReturn()) return false;
  if (alreadySent(opts.organizationId)) {
    clearPendingCheckoutReturn();
    return false;
  }
  if (typeof window.gtag !== 'function') return false;

  const plan = (opts.plan || 'base').trim().toLowerCase() === 'pro' ? 'pro' : 'base';
  const sessionId = (opts.sessionId || '').trim();

  window.gtag('event', 'sign_up', {
    method: 'stripe_trial',
    plan,
    ...(sessionId ? { transaction_id: sessionId } : {})
  });

  markSent(opts.organizationId);
  clearPendingCheckoutReturn();
  return true;
}
