import { expect, test } from '@playwright/test';

test('landing communicates product and shows call demo', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText(/every ring|book the job/i);
  await expect(page.getByRole('link', { name: 'See it answer a call' })).toBeVisible();
  await expect(page.getByText('Springfield, MA')).toBeVisible();
});
