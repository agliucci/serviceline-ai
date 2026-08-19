/// <reference types="@sveltejs/kit" />
import { describe, expect, it } from 'vitest';
import { branding } from './branding';

describe('branding', () => {
  it('exposes a product name', () => {
    expect(branding.productName.length).toBeGreaterThan(0);
  });
});
