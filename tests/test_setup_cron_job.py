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
    assert body["event_type"] == "check-freshness"
    assert body["client_payload"]["reason"] == "cron-job.org watchdog"
    assert job["notification"]["onFailure"] is True


def test_build_job_can_arm_a_single_minute_for_verification() -> None:
    job = setup_cron_job.build_job(TOKEN, minute=37)["job"]

    assert job["schedule"]["minutes"] == [37]
    assert job["schedule"]["hours"] == [-1]


def test_next_minute_wraps_inside_the_hour() -> None:
    assert setup_cron_job.next_minute(now=0) == 1
    assert setup_cron_job.next_minute(now=30 * 60 + 20) == 31
    # 23:59 is the last tick of the hour; the next one restarts at minute 0.
    assert setup_cron_job.next_minute(now=59 * 60 + 59) == 0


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
    # Verification must arm exactly one minute of the hour, never every minute:
    # each cron-job.org execution starts a watchdog run on GitHub.
    armed = json.loads(transport.requests[2].data)["job"]["schedule"]
    assert armed["minutes"] != [-1]
    assert len(armed["minutes"]) == 1
    assert 0 <= armed["minutes"][0] <= 59
    # The last call must put the job back on the hourly schedule.
    restored = json.loads(transport.requests[-1].data)["job"]["schedule"]
    assert restored["minutes"] == [0]

    output = capsys.readouterr()
    assert TOKEN not in output.out and TOKEN not in output.err
    assert API_KEY not in output.out and API_KEY not in output.err
    assert "204" in output.out


def test_verify_reports_a_failed_dispatch() -> None:
    transport = _Transport(
        [
            (200, {"jobs": [{"jobId": 7, "title": setup_cron_job.JOB_TITLE}]}),
            (200, {}),   # PATCH every minute
            (200, {"history": [{"date": 4102444800, "httpStatus": 401, "status": 4}]}),
            (200, {}),   # PATCH back to hourly
        ]
    )

    assert setup_cron_job.verify(API_KEY, TOKEN, opener=transport, sleep=lambda _: None) == 1


def test_verify_warns_when_more_than_one_execution_is_observed(capsys) -> None:
    transport = _Transport(
        [
            (200, {"jobs": [{"jobId": 7, "title": setup_cron_job.JOB_TITLE}]}),
            (200, {}),   # PATCH updating the job payload
            (200, {}),   # PATCH arming the single minute
            (200, {"history": [
                {"date": 4102444800, "httpStatus": 204, "status": 1},
                {"date": 4102444860, "httpStatus": 204, "status": 1},
            ]}),
            (200, {}),   # PATCH back to hourly
        ]
    )

    assert setup_cron_job.verify(API_KEY, TOKEN, opener=transport, sleep=lambda _: None) == 0

    captured = capsys.readouterr()
    assert "2 executions observed" in captured.err
    assert "\"executions_observed\": 2" in captured.out


def test_main_requires_both_credentials(monkeypatch, capsys) -> None:
    monkeypatch.delenv(setup_cron_job.API_KEY_ENV, raising=False)
    assert setup_cron_job.main(["--verify"]) == 2

    monkeypatch.setenv(setup_cron_job.API_KEY_ENV, API_KEY)
    monkeypatch.delenv(setup_cron_job.GITHUB_TOKEN_ENV, raising=False)
    assert setup_cron_job.main(["--verify"]) == 2
    assert setup_cron_job.GITHUB_TOKEN_ENV in capsys.readouterr().err
