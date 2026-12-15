"""Tests for the external-cron trigger that works around GitHub's throttled schedule."""

from __future__ import annotations

import json
from typing import Any

import pytest

from scripts import trigger_refresh

TOKEN = "ghp_example_token_value"


class _FakeResponse:
    def __init__(self, status: int, body: bytes = b"") -> None:
        self.status = status
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *args: Any) -> None:
        return None


class _Recorder:
    def __init__(self, status: int = 204, body: bytes = b"") -> None:
        self.status = status
        self.body = body
        self.requests: list[Any] = []

    def __call__(self, request: Any, timeout: float = 30.0) -> _FakeResponse:
        self.requests.append(request)
        return _FakeResponse(self.status, self.body)


def test_trigger_refresh_requires_a_token(monkeypatch, capsys) -> None:
    monkeypatch.delenv(trigger_refresh.TOKEN_ENV, raising=False)

    assert trigger_refresh.main([]) == 2
    assert trigger_refresh.TOKEN_ENV in capsys.readouterr().err


def test_trigger_refresh_posts_a_workflow_dispatch(monkeypatch, capsys) -> None:
    monkeypatch.setenv(trigger_refresh.TOKEN_ENV, TOKEN)
    recorder = _Recorder()

    assert trigger_refresh.main([], opener=recorder) == 0

    request = recorder.requests[0]
    assert request.full_url.endswith("/actions/workflows/data-crawl.yml/dispatches")
    assert request.get_method() == "POST"
    assert json.loads(request.data) == {
        "ref": "main",
        "inputs": {"refresh_reason": "external-cron"},
    }
    # The token authenticates the call but must never reach the output.
    assert request.get_header("Authorization") == f"Bearer {TOKEN}"
    output = capsys.readouterr()
    assert TOKEN not in output.out and TOKEN not in output.err
    assert "accepted" in output.out


def test_trigger_refresh_posts_a_repository_dispatch(monkeypatch) -> None:
    monkeypatch.setenv(trigger_refresh.TOKEN_ENV, TOKEN)
    recorder = _Recorder()

    assert trigger_refresh.main(["--event", "refresh-snapshot"], opener=recorder) == 0

    request = recorder.requests[0]
    assert request.full_url.endswith("/repos/tienspz/7_FINAL_DAFBE/dispatches")
    payload = json.loads(request.data)
    assert payload["event_type"] == "refresh-snapshot"
    assert payload["client_payload"]["source"] == "scripts.trigger_refresh"
    assert payload["client_payload"]["force_commit"] is False


@pytest.mark.parametrize("event", [None, "refresh-snapshot", "check-freshness"])
def test_trigger_refresh_force_commit_reaches_both_dispatch_events(monkeypatch, event) -> None:
    monkeypatch.setenv(trigger_refresh.TOKEN_ENV, TOKEN)
    recorder = _Recorder()
    argv = ["--force-commit"] if event is None else ["--event", event, "--force-commit"]

    assert trigger_refresh.main(argv, opener=recorder) == 0

    payload = json.loads(recorder.requests[0].data)
    if event is None:
        assert payload["inputs"]["force_commit"] == "true"
    else:
        assert payload["client_payload"]["force_commit"] is True


def test_trigger_refresh_reports_a_rejected_call(monkeypatch, capsys) -> None:
    monkeypatch.setenv(trigger_refresh.TOKEN_ENV, TOKEN)
    recorder = _Recorder(status=403, body=b'{"message":"Resource not accessible"}')

    assert trigger_refresh.main([], opener=recorder) == 1
    assert "403" in capsys.readouterr().err


def test_trigger_refresh_check_reads_the_repository(monkeypatch, capsys) -> None:
    monkeypatch.setenv(trigger_refresh.TOKEN_ENV, TOKEN)
    recorder = _Recorder(status=200, body=b'{"full_name":"tienspz/7_FINAL_DAFBE"}')

    assert trigger_refresh.main(["--check"], opener=recorder) == 0
    assert "tienspz/7_FINAL_DAFBE" in capsys.readouterr().out


@pytest.mark.parametrize("event", [None, "refresh-snapshot"])
def test_trigger_refresh_survives_a_network_failure(monkeypatch, event) -> None:
    import urllib.error

    monkeypatch.setenv(trigger_refresh.TOKEN_ENV, TOKEN)

    def failing(request: Any, timeout: float = 30.0) -> _FakeResponse:
        raise urllib.error.URLError("dns failure")

    argv = [] if event is None else ["--event", event]
    assert trigger_refresh.main(argv, opener=failing) == 1
