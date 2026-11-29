const { test, expect } = require('@playwright/test');

for (const lang of ['ru', 'en']) {
  test(`landing page /${lang}/ responds`, async ({ page }) => {
    const response = await page.goto(`/${lang}/`);
    expect(response.status()).toBe(200);
    await expect(page.locator('h1').first()).toBeVisible();
  });
}
