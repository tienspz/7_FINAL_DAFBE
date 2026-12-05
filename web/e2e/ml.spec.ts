import { test, expect } from '@playwright/test';

test.describe('ML Delivery Gate', () => {
  test('publishes the baseline, exposes the ML challenger, and renders all charts', async ({ page }) => {
    await page.goto('/ml');

    await expect(
      page.getByRole('heading', { name: 'Học máy trên dữ liệu đang có' })
    ).toBeVisible();
    await expect(page.getByText('Dự báo cơ sở', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('ML challenger', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('không được chọn', { exact: false }).first()).toBeVisible();
    // 5 delivery charts plus one placebo null histogram per CAR window.
    await expect(page.locator('.echarts-container')).toHaveCount(8);

    await expect(
      page.getByRole('heading', { name: 'Sự kiện AI & phản ứng giá' })
    ).toBeVisible();
    await expect(page.getByText('CI 95% CAR [-1,+1]', { exact: true })).toBeVisible();
    await expect(page.getByText('Độ nhạy quy ước ngày:', { exact: false })).toBeVisible();
    await expect(page.getByText('CAR [-1,+1] theo loại sự kiện', { exact: false })).toBeVisible();
    await expect(page.getByText('Benchmark thay thế QQQ', { exact: false })).toBeVisible();

    const bodyFontSize = await page.evaluate(
      () => getComputedStyle(document.body).fontSize
    );
    expect(bodyFontSize).toBe('17px');

    await page.getByRole('button', { name: 'Alphabet', exact: true }).click();
    await expect(page.getByText('141.890 M$', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('138.832 M$', { exact: true }).first()).toBeVisible();
  });
});
