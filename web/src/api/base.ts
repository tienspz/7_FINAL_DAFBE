/**
 * Resolve the AICOR backend origin for API and SSE requests.
 *
 * The Vercel deployment serves static files only, so the dashboard has to talk
 * to the backend service on a different origin. Set `VITE_AICOR_API_BASE` at
 * build time (see `.env.example`); when it is empty the requests stay
 * same-origin, which is what the Vite dev proxy and the local Docker setup
 * expect.
 */

export function apiBaseUrl(): string {
  const raw = import.meta.env.VITE_AICOR_API_BASE;
  return typeof raw === 'string' ? raw.trim().replace(/\/+$/, '') : '';
}

/**
 * True for a purely static deployment (Vercel without a backend host).
 *
 * Such a build has no SSE endpoint and /api/health intentionally returns 503
 * until CRON_SECRET is configured. Skipping both probes avoids console noise
 * and lets the dashboard use the committed JSON plus manifest freshness.
 */
export function isStaticDeployment(): boolean {
  return import.meta.env.VITE_AICOR_STATIC_ONLY === '1';
}

export function apiUrl(path: string): string {
  const base = apiBaseUrl();
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return base ? `${base}${normalized}` : normalized;
}
