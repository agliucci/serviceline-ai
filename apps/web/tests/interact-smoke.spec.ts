import { expect, test } from '@playwright/test';

test.describe('public site interactions', () => {
  test('intent chips update workflow', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto('/');
    await expect(page.getByText('Our heat stopped working sometime last night.')).toBeVisible({
      timeout: 10000
    });
    await page.getByRole('button', { name: 'No cooling', exact: true }).click();
    await expect(page.getByText('Showing workflow for No cooling')).toBeVisible();
  });

  test('mobile menu opens', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await page.locator('#mobile-menu-toggle').click();
    await expect(page.locator('#mobile-menu-toggle')).toHaveAttribute('aria-expanded', 'true');
    await expect(page.locator('#mobile-nav')).toBeVisible();
    await expect(page.locator('#mobile-nav').getByRole('link', { name: 'Get started' })).toBeVisible();
  });
});
