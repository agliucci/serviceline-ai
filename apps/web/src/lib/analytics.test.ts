import { describe, expect, it, beforeEach, vi } from 'vitest';
import { markStripeCheckoutReturn, trackStripeSignUpOnce } from './analytics';

function memoryStorage(): Storage {
  const map = new Map<string, string>();
  return {
    get length() {
      return map.size;
    },
    clear() {
      map.clear();
    },
    getItem(key: string) {
      return map.has(key) ? map.get(key)! : null;
    },
    key(index: number) {
      return [...map.keys()][index] ?? null;
    },
    removeItem(key: string) {
      map.delete(key);
    },
    setItem(key: string, value: string) {
      map.set(key, String(value));
    }
  };
}

describe('trackStripeSignUpOnce', () => {
  beforeEach(() => {
    const local = memoryStorage();
    const session = memoryStorage();
    vi.stubGlobal('localStorage', local);
    vi.stubGlobal('sessionStorage', session);
    vi.stubGlobal('window', {
      gtag: undefined as unknown,
      localStorage: local,
      sessionStorage: session
    });
  });

  it('does not fire without checkout return pending', () => {
    const gtag = vi.fn();
    window.gtag = gtag;
    expect(
      trackStripeSignUpOnce({
        organizationId: 'org-1',
        billingReady: true,
        plan: 'base'
      })
    ).toBe(false);
    expect(gtag).not.toHaveBeenCalled();
  });

  it('does not fire until billing is ready', () => {
    const gtag = vi.fn();
    window.gtag = gtag;
    markStripeCheckoutReturn('cs_test');
    expect(
      trackStripeSignUpOnce({
        organizationId: 'org-1',
        billingReady: false,
        plan: 'base',
        sessionId: 'cs_test'
      })
    ).toBe(false);
    expect(gtag).not.toHaveBeenCalled();
  });

  it('fires sign_up once after Stripe trial is confirmed', () => {
    const gtag = vi.fn();
    window.gtag = gtag;
    markStripeCheckoutReturn('cs_test');
    expect(
      trackStripeSignUpOnce({
        organizationId: 'org-1',
        billingReady: true,
        plan: 'pro',
        sessionId: 'cs_test'
      })
    ).toBe(true);
    expect(gtag).toHaveBeenCalledWith('event', 'sign_up', {
      method: 'stripe_trial',
      plan: 'pro',
      transaction_id: 'cs_test'
    });
    expect(
      trackStripeSignUpOnce({
        organizationId: 'org-1',
        billingReady: true,
        plan: 'pro',
        sessionId: 'cs_test'
      })
    ).toBe(false);
    expect(gtag).toHaveBeenCalledTimes(1);
  });
});
