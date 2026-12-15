#!/usr/bin/env python3
"""Create and verify the cron-job.org job that checks snapshot freshness hourly.

GitHub's own ``schedule`` fires the crawl ~3 times a day and can skip slots
entirely, so an external cron calls
``POST /repos/tienspz/7_FINAL_DAFBE/actions/workflows/data-watchdog.yml/dispatches``
(``workflow_dispatch``, ref ``main``) instead. The watchdog only dispatches a
crawl when the published snapshot is older than 14 hours, so an hourly job does
not start an hourly full crawl. ``workflow_dispatch`` needs a token with
*Actions: read and write*; a ``repository_dispatch`` on the same workflow would
need the broader *Contents: read and write*.

This helper drives the cron-job.org REST API (free tier, 100 API calls/day):

* ``--status``  show the job, its schedule and its last executions
* ``--verify``  create/update the job, arm one single execution in the next
  minute, confirm that execution reached GitHub, then restore the hourly
  schedule

The verification deliberately never widens the schedule to "every minute":
every cron-job.org execution starts a watchdog run, so a one-minute schedule
plus a polling window used to launch several overlapping runs. Arming a
single minute-of-hour fires at most once per hour, so the window can be short
without creating duplicates.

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
DISPATCH_URL = (
    "https://api.github.com/repos/tienspz/7_FINAL_DAFBE"
    "/actions/workflows/data-watchdog.yml/dispatches"
)
JOB_TITLE = "AICOR hourly snapshot refresh"
API_KEY_ENV = "CRONJOB_API_KEY"
GITHUB_TOKEN_ENV = "GITHUB_TOKEN_DISPATCH"

# cron-job.org RequestMethod: 1 = POST.
_POST = 1
# How long ``--verify`` waits for the single armed execution. A one-minute
# schedule with a 6 s poll used to sit through 2-3 fires; the minute-of-hour
# schedule below fires at most once per hour, and the window stays well under
# that so a missed execution is reported instead of retried.
VERIFY_WINDOW_SECONDS = 90
POLL_SECONDS = 5
VERIFY_ATTEMPTS = max(1, VERIFY_WINDOW_SECONDS // POLL_SECONDS)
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


def build_job(github_token: str, *, minute: int | None = None) -> dict[str, Any]:
    """Return the job payload: POST to the dispatch API with a Bearer token.

    ``minute`` defaults to the hourly schedule (``[0]``); pass one minute of the
    hour to arm a single verification execution.
    """
    schedule: dict[str, Any] = {
        "timezone": "UTC",
        "expiresAt": 0,
        "hours": [-1],
        "mdays": [-1],
        "months": [-1],
        "wdays": [-1],
        "minutes": [0 if minute is None else int(minute) % 60],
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
                "body": json.dumps({"ref": "main"}),
            },
            "notification": {"onFailure": True, "onDisable": True},
        }
    }


def next_minute(now: float | None = None) -> int:
    """Return the minute-of-hour of the next cron-job.org tick.

    A single minute-of-hour repeats only once an hour, so arming it triggers at
    most one crawl run no matter how long the caller watches the history.
    """
    current = time.time() if now is None else float(now)
    return int(current // 60 + 1) % 60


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


def _set_schedule(api_key: str, job_id: int, *, minute: int, opener: Opener | None) -> None:
    payload = build_job("placeholder", minute=minute)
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
    attempts: int = VERIFY_ATTEMPTS,
) -> tuple[dict[str, Any] | None, int]:
    """Return the earliest execution since ``since`` and how many were seen."""
    for _ in range(attempts):
        status, body = _call(
            "GET", f"/jobs/{job_id}/history", api_key=api_key, opener=opener
        )
        if status == 200 and isinstance(body, dict):
            runs = [
                item
                for item in body.get("history", [])
                if int(item.get("date", 0)) >= since and item.get("httpStatus")
            ]
            if runs:
                runs.sort(key=lambda item: int(item.get("date", 0)))
                return runs[0], len(runs)
        sleep(POLL_SECONDS)
    return None, 0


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
    """Create the hourly job, prove exactly one real execution, restore hourly."""
    job_id = _ensure_job(api_key, token, opener=opener)
    minute = next_minute()
    since = int(time.time()) - 5
    print(
        f"arming one verification run at minute {minute:02d} UTC "
        f"(waiting up to {VERIFY_WINDOW_SECONDS}s)"
    )
    _set_schedule(api_key, job_id, minute=minute, opener=opener)
    try:
        item, observed = _wait_for_execution(
            api_key, job_id, since=since, opener=opener, sleep=sleep
        )
    finally:
        _set_schedule(api_key, job_id, minute=0, opener=opener)
    if item is None:
        print("no cron-job.org execution observed; check the job in the console", file=sys.stderr)
        return 1
    if observed > 1:
        # Should not happen with a single minute-of-hour, but say so instead of
        # silently starting several crawl runs.
        print(
            f"warning: {observed} executions observed since arming the job; "
            "only the earliest is reported",
            file=sys.stderr,
        )
    print(
        json.dumps(
            {
                "jobId": job_id,
                "verification_minute": minute,
                "executions_observed": observed,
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
