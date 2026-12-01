import { defineConfig, devices } from '@playwright/test';

// CI serves the production build, so a spec cannot pass on a dev-only transform.
// Local runs keep the Vite dev server for fast feedback.
const ci = Boolean(process.env.CI);
const port = ci ? 4173 : 5173;
const baseURL = `http://localhost:${port}`;

export default defineConfig({
  testDir: './e2e',
  timeout: 30000,
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 0,
  workers: 1,
  reporter: 'list',
  use: {
    baseURL,
    trace: ci ? 'retain-on-failure' : 'off',
    screenshot: 'only-on-failure',
  },
  webServer: {
    // `dist/` must already exist: CI runs `npm run build` before this step.
    command: ci ? `npm run preview -- --port ${port} --strictPort` : 'npm run dev',
    url: baseURL,
    reuseExistingServer: !ci,
    timeout: 120000,
  },
  projects: [
    {
      name: 'Desktop Chrome',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } },
    },
    {
      name: 'Mobile Chrome',
      use: { ...devices['Pixel 5'], viewport: { width: 360, height: 640 } },
    },
  ],
});
