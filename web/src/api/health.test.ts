import { describe, expect, it } from 'vitest';

import {
  buildDispatchPlan,
  evaluateFreshness,
  headerValue,
  isAuthorized,
  staleAfterSeconds,
} from '../../api/health';

const NOW = Date.parse('2026-12-01T06:00:00Z');

describe('isAuthorized', () => {
  it('accepts only the bearer secret', () => {
    expect(isAuthorized('Bearer s3cret', 's3cret')).toBe(true);
    expect(isAuthorized('bearer s3cret', 's3cret')).toBe(true);
    expect(isAuthorized('Bearer wrong', 's3cret')).toBe(false);
    expect(isAuthorized('s3cret', 's3cret')).toBe(false);
    expect(isAuthorized(undefined, 's3cret')).toBe(false);
    expect(isAuthorized('Bearer s3cret', '')).toBe(false);
  });
});

describe('headerValue', () => {
  it('reads headers case-insensitively and unwraps arrays', () => {
    expect(headerValue({ Authorization: 'Bearer x' }, 'authorization')).toBe('Bearer x');
    expect(headerValue({ authorization: ['a', 'b'] }, 'authorization')).toBe('a');
    expect(headerValue({}, 'authorization')).toBeUndefined();
    expect(headerValue(undefined, 'authorization')).toBeUndefined();
  });
});

describe('evaluateFreshness', () => {
  it('marks a snapshot older than the threshold as stale', () => {
    const report = evaluateFreshness(
      { snapshot_version: 'v1', data_as_of: '2026-11-30', generated_at: '2026-11-30T00:00:00Z' },
      NOW,
      6 * 3600,
    );

    expect(report.stale).toBe(true);
    // 2026-11-30T00:00Z -> 2026-12-01T06:00Z is 30 hours, well past the threshold.
    expect(report.age_seconds).toBe(30 * 3600);
    expect(report.data_as_of).toBe('2026-11-30');
    expect(report.stale_after_seconds).toBe(6 * 3600);
  });

  it('treats a missing or unparseable generated_at as stale', () => {
    expect(evaluateFreshness({}, NOW, 21600).stale).toBe(true);
    expect(evaluateFreshness({ generated_at: 'not-a-date' }, NOW, 21600).stale).toBe(true);
    expect(evaluateFreshness({}, NOW, 21600).age_seconds).toBeNull();
  });

  it('keeps a fresh snapshot ok', () => {
    const report = evaluateFreshness(
      { generated_at: '2026-12-01T05:30:00Z', snapshot_version: 'v20261201.1' },
      NOW,
      21600,
    );

    expect(report.stale).toBe(false);
    expect(report.age_seconds).toBe(1800);
    expect(report.snapshot_version).toBe('v20261201.1');
  });
});

describe('staleAfterSeconds', () => {
  it('uses the environment override and falls back to six hours', () => {
    expect(staleAfterSeconds({ AICOR_STALE_AFTER_SECONDS: '900' })).toBe(900);
    expect(staleAfterSeconds({ AICOR_STALE_AFTER_SECONDS: '0' })).toBe(21600);
    expect(staleAfterSeconds({ AICOR_STALE_AFTER_SECONDS: 'abc' })).toBe(21600);
    expect(staleAfterSeconds({})).toBe(21600);
  });
});

describe('buildDispatchPlan', () => {
  it('returns null without a token or repository', () => {
    expect(buildDispatchPlan({})).toBeNull();
    expect(buildDispatchPlan({ token: 't' })).toBeNull();
    expect(buildDispatchPlan({ repository: 'o/r' })).toBeNull();
  });

  it('targets repository_dispatch with the refresh event', () => {
    const plan = buildDispatchPlan({
      repository: 'tienspz/7_FINAL_DAFBE',
      token: 't',
      reason: 'vercel-cron-stale',
    });

    expect(plan).not.toBeNull();
    expect(plan?.url).toBe('https://api.github.com/repos/tienspz/7_FINAL_DAFBE/dispatches');
    expect(plan?.init.method).toBe('POST');
    expect((plan?.init.headers as Record<string, string>).Authorization).toBe('Bearer t');
    const body = JSON.parse(String(plan?.init.body));
    expect(body.event_type).toBe('refresh-snapshot');
    expect(body.client_payload.reason).toBe('vercel-cron-stale');
    expect(body.client_payload.workflow).toBe('hourly-crawl.yml');
    expect(body.client_payload.ref).toBe('main');
  });
});
