"""Tests for the cron-job.org job that triggers the snapshot refresh."""

from __future__ import annotations

import json
from typing import Any

from scripts import setup_cron_job

TOKEN = "github_pat_example_value"
API_KEY = "cronjob_api_key_value"


class _FakeResponse:
    def __init__(self, status: int, body: Any) -> None:
        self.status = status
        self._body = json.dumps(body).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *args: Any) -> None:
        return None


class _Transport:
    """Replays canned responses and records the requests made."""

    def __init__(self, script: list[tuple[int, Any]]) -> None:
        self.script = list(script)
        self.requests: list[Any] = []

    def __call__(self, request: Any, timeout: float = 30.0) -> _FakeResponse:
        self.requests.append(request)
        status, body = self.script.pop(0) if self.script else (200, {})
        return _FakeResponse(status, body)


def test_build_job_posts_the_repository_dispatch_event() -> None:
    job = setup_cron_job.build_job(TOKEN)["job"]

    assert job["url"] == "https://api.github.com/repos/tienspz/7_FINAL_DAFBE/dispatches"
    assert job["requestMethod"] == 1  # POST
    assert job["schedule"]["minutes"] == [0]
    assert job["schedule"]["hours"] == [-1]
    assert job["schedule"]["timezone"] == "UTC"
    assert job["extendedData"]["headers"]["Authorization"] == f"Bearer {TOKEN}"
    body = json.loads(job["extendedData"]["body"])
    assert body["event_type"] == "refresh-snapshot"
    assert body["client_payload"]["reason"] == "cron-job.org"
    assert job["notification"]["onFailure"] is True


def test_build_job_can_run_every_minute_for_verification() -> None:
    job = setup_cron_job.build_job(TOKEN, every_minute=True)["job"]

    assert job["schedule"]["minutes"] == [-1]


def test_find_job_matches_the_refresh_job_only() -> None:
    jobs = [
        {"jobId": 1, "title": "something else"},
        {"jobId": 42, "title": setup_cron_job.JOB_TITLE},
    ]

    assert setup_cron_job.find_job(jobs)["jobId"] == 42
    assert setup_cron_job.find_job(jobs[:1]) is None


def test_verify_creates_the_job_proves_one_execution_and_restores_hourly(monkeypatch, capsys) -> None:
    transport = _Transport(
        [
            (200, {"jobs": []}),                       # GET /jobs
            (200, {"jobId": 42}),                      # PUT /jobs
            (200, {}),                                 # PATCH every minute
            (200, {"history": [{"date": 1, "httpStatus": 200}]}),  # too old
            (200, {"history": [{"date": 4102444800, "httpStatus": 204, "status": 1}]}),
            (200, {}),                                 # PATCH back to hourly
        ]
    )

    assert setup_cron_job.verify(API_KEY, TOKEN, opener=transport, sleep=lambda _: None) == 0

    methods = [(r.get_method(), r.full_url.rsplit("/api/v1", 1)[-1]) for r in transport.requests]
    assert methods[0][0] == "GET"
    assert methods[1][0] == "PUT"
    created = json.loads(transport.requests[1].data)["job"]
    assert created["extendedData"]["headers"]["Authorization"] == f"Bearer {TOKEN}"
    # The last call must put the job back on the hourly schedule.
    restored = json.loads(transport.requests[-1].data)["job"]["schedule"]
    assert restored["minutes"] == [0]

    output = capsys.readouterr()
    assert TOKEN not in output.out and TOKEN not in output.err
    assert API_KEY not in output.out and API_KEY not in output.err
    assert "204" in output.out


def test_verify_reports_a_failed_dispatch(monkeypatch) -> None:
    transport = _Transport(
        [
            (200, {"jobs": [{"jobId": 7, "title": setup_cron_job.JOB_TITLE}]}),
            (200, {}),   # PATCH every minute
            (200, {"history": [{"date": 4102444800, "httpStatus": 401, "status": 4}]}),
            (200, {}),   # PATCH back to hourly
        ]
    )

    assert setup_cron_job.verify(API_KEY, TOKEN, opener=transport, sleep=lambda _: None) == 1


def test_main_requires_both_credentials(monkeypatch, capsys) -> None:
    monkeypatch.delenv(setup_cron_job.API_KEY_ENV, raising=False)
    assert setup_cron_job.main(["--verify"]) == 2

    monkeypatch.setenv(setup_cron_job.API_KEY_ENV, API_KEY)
    monkeypatch.delenv(setup_cron_job.GITHUB_TOKEN_ENV, raising=False)
    assert setup_cron_job.main(["--verify"]) == 2
    assert setup_cron_job.GITHUB_TOKEN_ENV in capsys.readouterr().err
