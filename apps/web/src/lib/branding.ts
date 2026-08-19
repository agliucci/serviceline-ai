export const branding = {
  productName: import.meta.env.PUBLIC_PRODUCT_NAME ?? 'ServiceLine AI',
  tagline:
    import.meta.env.PUBLIC_TAGLINE ??
    'The AI receptionist built for HVAC service companies.',
  supportEmail: import.meta.env.PUBLIC_SUPPORT_EMAIL ?? 'support@example.com',
  legalEntity:
    import.meta.env.PUBLIC_LEGAL_ENTITY ??
    'Example Operator LLC (placeholder — replace before launch)'
};
