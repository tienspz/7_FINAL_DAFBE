#!/usr/bin/env python3
"""Trigger the snapshot refresh workflow from outside GitHub's scheduler.

GitHub only honours a fraction of ``schedule`` crons for public repositories:
between 2026-11-08 and 2026-12-01 an hourly cron ran 3.09 times a day (median
gap 7.9 hours), so the workflow now schedules two slots a day. This helper lets
an external cron (cron-job.org, UptimeRobot, a Vercel cron, a VPS crontab) ask
the freshness watchdog to check the snapshot, or trigger a crawl directly;
GitHub runs the dispatched workflow within seconds.

The token is read from ``GITHUB_TOKEN_DISPATCH`` and is never printed. Use a
fine-grained token with *Actions: read and write* on this repository for
``workflow_dispatch``, or *Contents: read and write* for ``repository_dispatch``
(``refresh-snapshot`` / ``check-freshness``).

Usage:
    python -m scripts.trigger_refresh                     # workflow_dispatch
    python -m scripts.trigger_refresh --force-commit      # refresh generated_at too
    python -m scripts.trigger_refresh --event refresh-snapshot   # repository_dispatch
    python -m scripts.trigger_refresh --event check-freshness --force-commit
    python -m scripts.trigger_refresh --check             # authenticate only
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any, Callable

REPOSITORY = "tienspz/7_FINAL_DAFBE"
WORKFLOW = "data-crawl.yml"
REF = "main"
EVENT = "refresh-snapshot"
API_BASE = "https://api.github.com"
TOKEN_ENV = "GITHUB_TOKEN_DISPATCH"
USER_AGENT = "aicor-refresh-trigger"

Opener = Callable[..., Any]


def _request(
    url: str,
    *,
    token: str,
    payload: dict[str, Any] | None = None,
    opener: Opener | None = None,
    timeout: float = 30.0,
) -> tuple[int, bytes]:
    """Return ``(status, body)``; HTTP errors are returned instead of raised."""
    request = urllib.request.Request(
        url,
        data=None if payload is None else json.dumps(payload).encode("utf-8"),
        method="GET" if payload is None else "POST",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": USER_AGENT,
        },
    )
    if payload is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with (opener or urllib.request.urlopen)(request, timeout=timeout) as response:
            return int(response.status), response.read()
    except urllib.error.HTTPError as error:
        return int(error.code), error.read() or b""
    except urllib.error.URLError as error:
        return 0, str(error.reason).encode("utf-8", "replace")


def dispatch(
    *,
    token: str,
    repository: str = REPOSITORY,
    workflow: str = WORKFLOW,
    ref: str = REF,
    event: str | None = None,
    reason: str = "external-cron",
    force_commit: bool = False,
    opener: Opener | None = None,
) -> int:
    """Ask GitHub to run the crawl or watchdog now; 0 when accepted."""
    if event:
        # Any cron service can POST /repos/{repo}/dispatches with this event
        # type; the crawl listens for ``refresh-snapshot`` and the watchdog for
        # ``check-freshness``.
        url = f"{API_BASE}/repos/{repository}/dispatches"
        payload: dict[str, Any] = {
            "event_type": event,
            "client_payload": {
                "reason": reason,
                "source": "scripts.trigger_refresh",
                "force_commit": bool(force_commit),
            },
        }
        expected = (204,)
    else:
        url = f"{API_BASE}/repos/{repository}/actions/workflows/{workflow}/dispatches"
        inputs: dict[str, Any] = {"refresh_reason": reason[:200]}
        if force_commit:
            inputs["force_commit"] = "true"
        payload = {"ref": ref, "inputs": inputs}
        expected = (204,)

    status, body = _request(url, token=token, payload=payload, opener=opener)
    if status in expected:
        print(f"refresh accepted (HTTP {status})")
        watch_workflow = "data-watchdog.yml" if event == "check-freshness" else workflow
        print(f"watch: https://github.com/{repository}/actions/workflows/{watch_workflow}")
        return 0
    detail = body.decode("utf-8", "replace").strip()[:400]
    print(f"refresh rejected (HTTP {status or 'network error'}): {detail}", file=sys.stderr)
    return 1


def check_token(*, token: str, opener: Opener | None = None) -> int:
    """Confirm the token can see the repository before a cron relies on it."""
    status, body = _request(f"{API_BASE}/repos/{REPOSITORY}", token=token, opener=opener)
    if status != 200:
        print(f"token check failed (HTTP {status or 'network error'})", file=sys.stderr)
        return 1
    try:
        name = json.loads(body)["full_name"]
    except (KeyError, json.JSONDecodeError):
        name = REPOSITORY
    print(f"token can read {name}")
    return 0


def main(argv: list[str] | None = None, opener: Opener | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", default=None, help="Use repository_dispatch with this event type")
    parser.add_argument("--reason", default="external-cron", help="Recorded in the run's payload")
    parser.add_argument(
        "--force-commit",
        action="store_true",
        help="Refresh generated_at even when the semantic fingerprint did not change",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Only verify that the token can read the repository",
    )
    args = parser.parse_args(argv)

    token = os.environ.get(TOKEN_ENV, "").strip()
    if not token:
        print(
            f"{TOKEN_ENV} is not set; create a token with Actions: read and write "
            "(workflow_dispatch) or Contents: read and write (repository_dispatch) "
            "and export it before running this script.",
            file=sys.stderr,
        )
        return 2
    if args.check:
        return check_token(token=token, opener=opener)
    return dispatch(
        token=token,
        event=args.event,
        reason=args.reason,
        force_commit=args.force_commit,
        opener=opener,
    )


if __name__ == "__main__":
    raise SystemExit(main())
