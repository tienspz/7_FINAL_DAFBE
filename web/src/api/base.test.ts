import { afterEach, describe, expect, it, vi } from 'vitest';
import { apiBaseUrl, apiUrl, isStaticDeployment } from './base';

describe('apiUrl', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it('stays same-origin when no backend base is configured', () => {
    vi.stubEnv('VITE_AICOR_API_BASE', '');
    expect(apiBaseUrl()).toBe('');
    expect(apiUrl('/api/health')).toBe('/api/health');
  });

  it('joins a configured backend origin and trims trailing slashes', () => {
    vi.stubEnv('VITE_AICOR_API_BASE', 'https://aicor-api.example.com//');
    expect(apiUrl('/api/data/financials')).toBe(
      'https://aicor-api.example.com/api/data/financials'
    );
  });

  it('adds the leading slash for a bare path', () => {
    vi.stubEnv('VITE_AICOR_API_BASE', 'https://aicor-api.example.com');
    expect(apiUrl('api/events')).toBe('https://aicor-api.example.com/api/events');
  });

  it('marks a static Vercel build so API probes are skipped', () => {
    vi.stubEnv('VITE_AICOR_STATIC_ONLY', '1');
    expect(isStaticDeployment()).toBe(true);
    vi.stubEnv('VITE_AICOR_STATIC_ONLY', '');
    expect(isStaticDeployment()).toBe(false);
  });
});
