const rawSupport = import.meta.env.PUBLIC_SUPPORT_EMAIL ?? '';
const rawLegal = import.meta.env.PUBLIC_LEGAL_ENTITY ?? '';
const rawBooking = import.meta.env.PUBLIC_BOOKING_URL ?? '';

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

export const branding = {
  productName: import.meta.env.PUBLIC_PRODUCT_NAME ?? 'ServiceLine AI',
  tagline:
    import.meta.env.PUBLIC_TAGLINE ??
    'The AI receptionist built for HVAC service companies.',
  /** Empty when unset or still a launch placeholder — do not render on public pages. */
  supportEmail: isPlaceholder(rawSupport) ? '' : rawSupport,
  legalEntity: isPlaceholder(rawLegal) ? 'ServiceLine AI' : rawLegal,
  /** Sales / founder walkthrough calendar. Empty until PUBLIC_BOOKING_URL is set. */
  bookingUrl: isHttpUrl(rawBooking.trim()) ? rawBooking.trim() : ''
};
