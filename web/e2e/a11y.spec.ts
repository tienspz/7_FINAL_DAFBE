import { test, expect, type Page } from '@playwright/test';

// Dependency-free smoke: the invariants a keyboard/screen-reader user needs on
// every page. Deliberately cheap (no axe scan) so it stays inside the e2e suite.
const PAGES = ['/', '/investor', '/financials', '/ai', '/decision', '/methodology', '/ml'];

const audit = (page: Page) =>
  page.evaluate(() => {
    const issues: string[] = [];
    if (!document.documentElement.getAttribute('lang')) {
      issues.push('<html> is missing lang');
    }

    const h1s = document.querySelectorAll('main h1');
    if (h1s.length !== 1) {
      issues.push(`expected exactly one <h1> inside <main>, found ${h1s.length}`);
    }
    if (!document.querySelector('main')) {
      issues.push('missing <main> landmark');
    }
    // The site menu lives in a drawer that is only mounted when open, so the
    // invariant that holds on every page is the topbar banner landmark.
    if (!document.querySelector('header')) {
      issues.push('missing <header> banner landmark');
    }

    const isHidden = (element: Element) =>
      Boolean(element.closest('[aria-hidden="true"]')) || (element as HTMLElement).hidden;

    document.querySelectorAll('button, a[href]').forEach((element) => {
      if (isHidden(element)) return;
      const name = (
        element.getAttribute('aria-label') ??
        element.getAttribute('title') ??
        element.textContent ??
        ''
      ).trim();
      if (!name) {
        issues.push(`<${element.tagName.toLowerCase()}> has no accessible name`);
      }
    });

    document.querySelectorAll('img').forEach((image) => {
      if (!image.hasAttribute('alt')) {
        issues.push(`<img> without alt: ${image.getAttribute('src') ?? '(no src)'}`);
      }
    });

    document.querySelectorAll('[tabindex]').forEach((element) => {
      if (Number(element.getAttribute('tabindex')) > 0) {
        issues.push(`positive tabindex on <${element.tagName.toLowerCase()}>`);
      }
    });

    return issues;
  });

for (const path of PAGES) {
  test(`a11y smoke ${path}`, async ({ page }) => {
    await page.goto(path);
    await expect(page.locator('main h1').first()).toBeVisible();

    expect(await page.evaluate(() => document.documentElement.lang)).not.toBe('');
    expect(await audit(page)).toEqual([]);
  });
}
