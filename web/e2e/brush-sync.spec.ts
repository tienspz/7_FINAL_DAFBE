import { test, expect } from '@playwright/test';

test.describe('Quarter brush and shared crosshair', () => {
  test('brushing a quarter range zooms both charts and filters the table', async ({ page }) => {
    test.skip((page.viewportSize()?.width ?? 0) <= 600, 'drag gesture is desktop-only');
    await page.goto('/financials');

    const start = page.locator('button[data-quarter="2024-Q1"]');
    const end = page.locator('button[data-quarter="2025-Q1"]');
    const from = await start.boundingBox();
    const to = await end.boundingBox();
    if (!from || !to) throw new Error('Quarter ruler must expose both quarters');

    await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
    await page.mouse.down();
    await page.mouse.move(to.x + to.width / 2, to.y + to.height / 2, { steps: 8 });
    await page.mouse.up();

    await expect(page).toHaveURL(/from=2024-Q1&to=2025-Q1/);
    await expect(page.locator('button[data-quarter][aria-pressed="true"]')).toHaveCount(5);
    // Five quarters, two companies each.
    await expect(page.locator('table').last().locator('tbody tr')).toHaveCount(10);

    await page.getByRole('button', { name: 'Toàn bộ' }).click();
    await expect(page).not.toHaveURL(/from=/);
    await expect(page.locator('table').last().locator('tbody tr')).not.toHaveCount(10);
  });

  test('a single click still selects one quarter', async ({ page }) => {
    await page.goto('/financials');
    await page.locator('button[data-quarter="2023-Q2"]').click();
    await expect(page).toHaveURL(/q=2023-Q2/);
    await expect(page.locator('button[data-quarter][aria-pressed="true"]')).toHaveCount(1);
  });

  test('moving the pointer over one chart shows the crosshair on both', async ({ page }) => {
    await page.goto('/financials');
    const charts = page.locator('.echarts-container');
    await expect(charts).toHaveCount(2);
    await page.waitForFunction(
      () => document.querySelectorAll('.echarts-container[data-chart-loaded="true"]').length === 2
    );

    await charts.first().scrollIntoViewIfNeeded();
    const box = await charts.first().boundingBox();
    if (!box) throw new Error('Chart must have a layout box');
    await page.mouse.move(box.x + box.width * 0.55, box.y + box.height * 0.5);

    await expect.poll(async () => {
      const texts = await charts.evaluateAll((nodes) => nodes.map((node) => node.innerText || ''));
      const quarter = texts[0]?.match(/20\d\d-Q\d/)?.[0];
      return Boolean(quarter && texts[1]?.includes(quarter));
    }).toBeTruthy();
  });
});
