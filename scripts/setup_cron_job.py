#!/usr/bin/env python3
"""Create and verify the cron-job.org job that refreshes the snapshot hourly.

GitHub's own ``schedule`` fires the crawl ~3 times a day, so an external cron
calls ``POST /repos/tienspz/7_FINAL_DAFBE/dispatches`` with event type
``refresh-snapshot`` instead; GitHub then starts the run within seconds.

This helper drives the cron-job.org REST API (free tier, 100 API calls/day):

* ``--status``  show the job, its schedule and its last executions
* ``--verify``  create/update the job, let cron-job.org fire it once on a
  one-minute schedule, confirm the execution reached GitHub, then restore the
  hourly schedule

Credentials are read from the environment and never printed:

* ``CRONJOB_API_KEY``       cron-job.org Console → Settings → API key
* ``GITHUB_TOKEN_DISPATCH`` fine-grained PAT with Actions: read and write

Usage:
    python -m scripts.setup_cron_job --status
    python -m scripts.setup_cron_job --verify
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Callable

API = "https://api.cron-job.org"
DISPATCH_URL = "https://api.github.com/repos/tienspz/7_FINAL_DAFBE/dispatches"
JOB_TITLE = "AICOR hourly snapshot refresh"
API_KEY_ENV = "CRONJOB_API_KEY"
GITHUB_TOKEN_ENV = "GITHUB_TOKEN_DISPATCH"

# cron-job.org RequestMethod: 1 = POST.
_POST = 1
Opener = Callable[..., Any]


def _call(
    method: str,
    path: str,
    *,
    api_key: str,
    payload: dict[str, Any] | None = None,
    opener: Opener | None = None,
    timeout: float = 30.0,
) -> tuple[int, Any]:
    """Return ``(status, decoded_json_or_text)``; errors are returned, not raised."""
    request = urllib.request.Request(
        f"{API}{path}",
        data=None if payload is None else json.dumps(payload).encode("utf-8"),
        method=method,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with (opener or urllib.request.urlopen)(request, timeout=timeout) as response:
            return int(response.status), _decode(response.read())
    except urllib.error.HTTPError as error:
        return int(error.code), _decode(error.read() or b"")
    except urllib.error.URLError as error:
        return 0, str(error.reason)


def _decode(body: bytes) -> Any:
    if not body:
        return {}
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return body.decode("utf-8", "replace")[:400]


def build_job(github_token: str, *, every_minute: bool = False) -> dict[str, Any]:
    """Return the job payload: POST to the dispatch API with a Bearer token."""
    schedule: dict[str, Any] = {
        "timezone": "UTC",
        "expiresAt": 0,
        "hours": [-1],
        "mdays": [-1],
        "months": [-1],
        "wdays": [-1],
        "minutes": [-1] if every_minute else [0],
    }
    return {
        "job": {
            "title": JOB_TITLE,
            "url": DISPATCH_URL,
            "enabled": True,
            "saveResponses": True,
            "requestMethod": _POST,
            "requestTimeout": 30,
            "schedule": schedule,
            "extendedData": {
                "headers": {
                    "Authorization": f"Bearer {github_token}",
                    "Accept": "application/vnd.github+json",
                    "Content-Type": "application/json",
                },
                "body": json.dumps(
                    {
                        "event_type": "refresh-snapshot",
                        "client_payload": {"reason": "cron-job.org"},
                    }
                ),
            },
            "notification": {"onFailure": True, "onDisable": True},
        }
    }


def find_job(jobs: list[dict[str, Any]]) -> dict[str, Any] | None:
    for job in jobs:
        if job.get("title") == JOB_TITLE:
            return job
    return None


def _ensure_job(api_key: str, token: str, *, opener: Opener | None) -> int:
    status, body = _call("GET", "/jobs", api_key=api_key, opener=opener)
    if status != 200 or not isinstance(body, dict):
        raise RuntimeError(f"cron-job.org /jobs failed (HTTP {status})")
    existing = find_job(body.get("jobs", []))
    payload = build_job(token)
    if existing:
        job_id = int(existing["jobId"])
        status, _ = _call(
            "PATCH", f"/jobs/{job_id}", api_key=api_key, payload=payload, opener=opener
        )
        if status >= 300:
            raise RuntimeError(f"cron-job.org update failed (HTTP {status})")
        print(f"updated job {job_id}")
        return job_id
    status, body = _call("PUT", "/jobs", api_key=api_key, payload=payload, opener=opener)
    if status >= 300 or not isinstance(body, dict) or "jobId" not in body:
        raise RuntimeError(f"cron-job.org create failed (HTTP {status})")
    print(f"created job {body['jobId']}")
    return int(body["jobId"])


def _set_every_minute(api_key: str, job_id: int, *, every_minute: bool, opener: Opener | None) -> None:
    payload = build_job("placeholder", every_minute=every_minute)
    # Only the schedule is patched here; the stored token stays untouched.
    status, _ = _call(
        "PATCH",
        f"/jobs/{job_id}",
        api_key=api_key,
        payload={"job": {"schedule": payload["job"]["schedule"]}},
        opener=opener,
    )
    if status >= 300:
        raise RuntimeError(f"cron-job.org schedule update failed (HTTP {status})")


def _wait_for_execution(
    api_key: str,
    job_id: int,
    *,
    since: int,
    opener: Opener | None,
    sleep: Callable[[float], None],
    attempts: int = 30,
) -> dict[str, Any] | None:
    for _ in range(attempts):
        status, body = _call(
            "GET", f"/jobs/{job_id}/history", api_key=api_key, opener=opener
        )
        if status == 200 and isinstance(body, dict):
            for item in body.get("history", []):
                if int(item.get("date", 0)) >= since and item.get("httpStatus"):
                    return item
        sleep(6)
    return None


def status(api_key: str, *, opener: Opener | None = None) -> int:
    code, body = _call("GET", "/jobs", api_key=api_key, opener=opener)
    if code != 200 or not isinstance(body, dict):
        print(f"cannot list jobs (HTTP {code})", file=sys.stderr)
        return 1
    job = find_job(body.get("jobs", []))
    if not job:
        print("job not created yet; run with --verify to create it")
        return 1
    schedule = job.get("schedule", {})
    print(
        json.dumps(
            {
                "jobId": job["jobId"],
                "enabled": job.get("enabled"),
                "url": job.get("url"),
                "minutes": schedule.get("minutes"),
                "hours": schedule.get("hours"),
                "timezone": schedule.get("timezone"),
                "lastExecution": job.get("lastExecution"),
                "nextExecution": job.get("nextExecution"),
                "lastStatus": job.get("lastStatus"),
            },
            indent=2,
        )
    )
    return 0


def verify(
    api_key: str,
    token: str,
    *,
    opener: Opener | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Create the hourly job, prove one real execution, then restore hourly."""
    job_id = _ensure_job(api_key, token, opener=opener)
    since = int(time.time()) - 5
    print("switching the job to every-minute for one verification run")
    _set_every_minute(api_key, job_id, every_minute=True, opener=opener)
    try:
        item = _wait_for_execution(
            api_key, job_id, since=since, opener=opener, sleep=sleep
        )
    finally:
        _set_every_minute(api_key, job_id, every_minute=False, opener=opener)
    if item is None:
        print("no cron-job.org execution observed; check the job in the console", file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "jobId": job_id,
                "executed_at": item.get("date"),
                "planned_at": item.get("datePlanned"),
                "httpStatus": item.get("httpStatus"),
                "status": item.get("status"),
                "statusText": item.get("statusText"),
                "duration_ms": item.get("duration"),
            },
            indent=2,
        )
    )
    ok = int(item.get("httpStatus", 0)) in (204, 201) and int(item.get("status", 0)) == 1
    print("cron-job.org delivered the dispatch" if ok else "cron-job.org call failed")
    print("hourly schedule restored (minutes [0], UTC)")
    return 0 if ok else 1


def main(argv: list[str] | None = None, opener: Opener | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--status", action="store_true", help="Show the job and its schedule")
    mode.add_argument("--verify", action="store_true", help="Create the job and prove one execution")
    args = parser.parse_args(argv)

    api_key = os.environ.get(API_KEY_ENV, "").strip()
    if not api_key:
        print(f"{API_KEY_ENV} is not set (cron-job.org Console → Settings).", file=sys.stderr)
        return 2
    if args.status:
        return status(api_key, opener=opener)
    token = os.environ.get(GITHUB_TOKEN_ENV, "").strip()
    if not token:
        print(f"{GITHUB_TOKEN_ENV} is not set.", file=sys.stderr)
        return 2
    try:
        return verify(api_key, token, opener=opener)
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
