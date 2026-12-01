/**
 * GET|POST /api/health — Vercel Cron probe for snapshot freshness (SPEC DP-05).
 *
 * Vercel Cron sends `Authorization: Bearer $CRON_SECRET`; the same secret keeps
 * the endpoint private (NFR-11a) and mirrors `backend/server.py`, where an unset
 * secret disables the endpoint with 503. When the published manifest is older
 * than `AICOR_STALE_AFTER_SECONDS` the handler asks GitHub to start the crawl
 * again (`repository_dispatch: refresh-snapshot`), so a stalled GitHub schedule
 * still refreshes the site.
 */

import { timingSafeEqual } from "node:crypto";

// The crawl now runs two slots a day (22:17 and 13:17 UTC), so the normal
// worst-case age is 15 h; 16 h marks a real stall instead of every morning.
const DEFAULT_STALE_AFTER_SECONDS = 57600;
const DEFAULT_WORKFLOW = "data-crawl.yml";
const DEFAULT_REF = "main";
const REFRESH_EVENT = "refresh-snapshot";

export interface HealthRequest {
  method?: string;
  headers: Record<string, string | string[] | undefined>;
}

export interface HealthResponse {
  statusCode: number;
  setHeader(name: string, value: string): void;
  end(body?: string): void;
}

export interface ManifestSummary {
  snapshot_version?: unknown;
  data_as_of?: unknown;
  generated_at?: unknown;
}

export interface FreshnessReport {
  snapshot_version: string | null;
  data_as_of: string | null;
  generated_at: string | null;
  age_seconds: number | null;
  stale_after_seconds: number;
  stale: boolean;
}

export interface DispatchOptions {
  repository?: string;
  workflow?: string;
  ref?: string;
  reason?: string;
  token?: string;
}

export interface DispatchPlan {
  url: string;
  init: RequestInit;
}

export function headerValue(
  headers: HealthRequest["headers"] | undefined,
  name: string,
): string | undefined {
  if (!headers) {
    return undefined;
  }
  const wanted = name.toLowerCase();
  for (const [key, raw] of Object.entries(headers)) {
    if (key.toLowerCase() !== wanted) {
      continue;
    }
    if (Array.isArray(raw)) {
      return raw[0];
    }
    return raw;
  }
  return undefined;
}

function secretsMatch(provided: string, expected: string): boolean {
  const left = Buffer.from(provided, "utf8");
  const right = Buffer.from(expected, "utf8");
  if (left.length !== right.length) {
    return false;
  }
  return timingSafeEqual(left, right);
}

export function isAuthorized(header: string | undefined, secret: string): boolean {
  if (!secret || !header) {
    return false;
  }
  const prefix = "bearer ";
  if (header.slice(0, prefix.length).toLowerCase() !== prefix) {
    return false;
  }
  return secretsMatch(header.slice(prefix.length).trim(), secret);
}

export function staleAfterSeconds(
  env: Record<string, string | undefined> = process.env,
): number {
  const configured = Number(env.AICOR_STALE_AFTER_SECONDS ?? "");
  if (Number.isFinite(configured) && configured > 0) {
    return Math.floor(configured);
  }
  return DEFAULT_STALE_AFTER_SECONDS;
}

export function evaluateFreshness(
  manifest: ManifestSummary,
  nowMs: number,
  staleAfter: number,
): FreshnessReport {
  const generatedAt =
    typeof manifest.generated_at === "string" ? manifest.generated_at : null;
  const parsed = generatedAt ? Date.parse(generatedAt) : Number.NaN;
  const ageSeconds = Number.isFinite(parsed)
    ? Math.max(0, Math.round((nowMs - parsed) / 1000))
    : null;
  return {
    snapshot_version:
      typeof manifest.snapshot_version === "string" ? manifest.snapshot_version : null,
    data_as_of: typeof manifest.data_as_of === "string" ? manifest.data_as_of : null,
    generated_at: generatedAt,
    age_seconds: ageSeconds,
    stale_after_seconds: staleAfter,
    // An unknown generated_at counts as stale: otherwise a manifest that cannot
    // be dated would silently look fresh.
    stale: ageSeconds === null || ageSeconds > staleAfter,
  };
}

export function buildDispatchPlan(options: DispatchOptions): DispatchPlan | null {
  const { repository, token } = options;
  if (!repository || !token) {
    return null;
  }
  return {
    url: `https://api.github.com/repos/${repository}/dispatches`,
    init: {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": "aicor-vercel-health",
      },
      body: JSON.stringify({
        event_type: REFRESH_EVENT,
        client_payload: {
          reason: options.reason ?? "vercel-cron",
          workflow: options.workflow ?? DEFAULT_WORKFLOW,
          ref: options.ref ?? DEFAULT_REF,
        },
      }),
    },
  };
}

function requestOrigin(request: HealthRequest): string | null {
  const proto = headerValue(request.headers, "x-forwarded-proto") ?? "https";
  const host = headerValue(request.headers, "host");
  if (!host || (proto !== "http" && proto !== "https")) {
    return null;
  }
  return `${proto}://${host}`;
}

function send(
  response: HealthResponse,
  status: number,
  payload: Record<string, unknown>,
): void {
  response.statusCode = status;
  response.setHeader("Content-Type", "application/json; charset=utf-8");
  response.setHeader("Cache-Control", "no-store");
  response.end(JSON.stringify(payload));
}

export default async function handler(
  request: HealthRequest,
  response: HealthResponse,
): Promise<void> {
  const secret = (process.env.CRON_SECRET ?? "").trim();
  if (!secret) {
    send(response, 503, {
      status: "unavailable",
      reason: "CRON_SECRET is not configured, so the probe is disabled",
    });
    return;
  }
  if (!isAuthorized(headerValue(request.headers, "authorization"), secret)) {
    send(response, 401, { status: "unauthorized" });
    return;
  }
  const method = (request.method ?? "GET").toUpperCase();
  if (method !== "GET" && method !== "POST") {
    response.setHeader("Allow", "GET, POST");
    send(response, 405, { status: "method_not_allowed" });
    return;
  }
  const origin = requestOrigin(request);
  if (!origin) {
    send(response, 500, { status: "error", reason: "cannot derive the request origin" });
    return;
  }

  let manifest: ManifestSummary;
  try {
    const manifestResponse = await fetch(`${origin}/data/manifest.json`, {
      cache: "no-store",
    });
    if (!manifestResponse.ok) {
      throw new Error(`GET /data/manifest.json -> ${manifestResponse.status}`);
    }
    manifest = (await manifestResponse.json()) as ManifestSummary;
  } catch (error) {
    send(response, 503, {
      status: "unavailable",
      reason: `manifest.json is not readable: ${String(error)}`,
    });
    return;
  }

  const freshness = evaluateFreshness(manifest, Date.now(), staleAfterSeconds());
  let dispatched = false;
  let dispatchReason = freshness.stale ? "stale" : "fresh";
  if (freshness.stale) {
    const plan = buildDispatchPlan({
      repository: process.env.AICOR_GITHUB_REPOSITORY,
      workflow: process.env.AICOR_GITHUB_WORKFLOW,
      ref: process.env.AICOR_GITHUB_REF,
      reason: "vercel-cron-stale",
      token: process.env.GITHUB_TOKEN_DISPATCH,
    });
    if (!plan) {
      dispatchReason =
        "stale but AICOR_GITHUB_REPOSITORY / GITHUB_TOKEN_DISPATCH are not configured";
    } else {
      try {
        const dispatchResponse = await fetch(plan.url, plan.init);
        if (dispatchResponse.status !== 204) {
          throw new Error(`GitHub dispatch -> ${dispatchResponse.status}`);
        }
        dispatched = true;
      } catch (error) {
        dispatchReason = `dispatch failed: ${String(error)}`;
      }
    }
  }

  send(response, 200, {
    status: freshness.stale ? "degraded" : "ok",
    freshness,
    dispatched,
    dispatch_reason: dispatchReason,
  });
}
