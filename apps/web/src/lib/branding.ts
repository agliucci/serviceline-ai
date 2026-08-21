const rawSupport = import.meta.env.PUBLIC_SUPPORT_EMAIL ?? '';
const rawLegal = import.meta.env.PUBLIC_LEGAL_ENTITY ?? '';

function isPlaceholder(value: string) {
  const v = value.toLowerCase();
  return !value || v.includes('example.com') || v.includes('placeholder') || v.includes('example operator');
}

export const branding = {
  productName: import.meta.env.PUBLIC_PRODUCT_NAME ?? 'ServiceLine AI',
  tagline:
    import.meta.env.PUBLIC_TAGLINE ??
    'The AI receptionist built for HVAC service companies.',
  /** Empty when unset or still a launch placeholder — do not render on public pages. */
  supportEmail: isPlaceholder(rawSupport) ? '' : rawSupport,
  legalEntity: isPlaceholder(rawLegal) ? 'ServiceLine AI' : rawLegal
};
