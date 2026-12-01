"""Tests for the snapshot-age warning that detects a silently dead cron."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts import check_snapshot_age

NOW = datetime(2026, 11, 30, 12, 0, 0, tzinfo=timezone.utc)


def write_manifest(path: Path, generated_at: str, version: str = "v20261130.1") -> Path:
    path.write_text(
        json.dumps({"snapshot_version": version, "generated_at": generated_at}),
        encoding="utf-8",
    )
    return path


def test_fresh_snapshot_does_not_warn(tmp_path, capsys) -> None:
    manifest = write_manifest(tmp_path / "manifest.json", "2026-11-30T11:15:00Z")

    assert check_snapshot_age.check(manifest_path=manifest, now=NOW) == 0

    captured = capsys.readouterr()
    assert "::warning::" not in captured.out
    assert "v20261130.1" in captured.out


def test_old_snapshot_warns_but_stays_non_fatal(tmp_path, capsys) -> None:
    manifest = write_manifest(tmp_path / "manifest.json", "2026-11-30T05:00:00Z")

    assert check_snapshot_age.check(manifest_path=manifest, now=NOW) == 0

    captured = capsys.readouterr()
    assert "::warning::" in captured.out
    assert "7.0 giờ" in captured.out
    assert "cron có thể đã ngừng chạy" in captured.out
    assert "cron có thể đã ngừng chạy" in captured.err


def test_strict_mode_fails_on_an_old_snapshot(tmp_path) -> None:
    manifest = write_manifest(tmp_path / "manifest.json", "2026-11-30T05:00:00Z")

    assert check_snapshot_age.check(manifest_path=manifest, now=NOW, strict=True) == 1


def test_threshold_is_inclusive(tmp_path, capsys) -> None:
    manifest = write_manifest(tmp_path / "manifest.json", "2026-11-30T09:00:00Z")

    assert check_snapshot_age.check(manifest_path=manifest, now=NOW, max_age_hours=3) == 0
    assert "::warning::" not in capsys.readouterr().out


def test_missing_generated_at_warns(tmp_path, capsys) -> None:
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"snapshot_version": "v20261130.9"}), encoding="utf-8")

    assert check_snapshot_age.check(manifest_path=manifest, now=NOW) == 0

    captured = capsys.readouterr()
    assert "::warning::" in captured.out
    assert "generated_at" in captured.out


def test_unreadable_manifest_warns_and_strict_fails(tmp_path, capsys) -> None:
    missing = tmp_path / "missing.json"

    assert check_snapshot_age.check(manifest_path=missing, now=NOW) == 0
    assert "::warning::" in capsys.readouterr().out
    assert check_snapshot_age.check(manifest_path=missing, now=NOW, strict=True) == 1


def test_env_threshold_is_used_by_main(tmp_path, monkeypatch, capsys) -> None:
    # main() evaluates against the wall clock, so the fixture must be relative to
    # it: a hard-coded date turns this test red as soon as that date is 12h old.
    recent = (datetime.now(timezone.utc) - timedelta(hours=5)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    manifest = write_manifest(tmp_path / "manifest.json", recent)
    monkeypatch.setenv(check_snapshot_age.MAX_AGE_ENV, "12")

    assert check_snapshot_age.main(["--manifest", str(manifest), "--strict"]) == 0
    assert "::warning::" not in capsys.readouterr().out


def test_step_summary_receives_the_warning(tmp_path, monkeypatch) -> None:
    recent = (datetime.now(timezone.utc) - timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = write_manifest(tmp_path / "manifest.json", recent)
    summary = tmp_path / "summary.md"
    monkeypatch.setenv(check_snapshot_age.SUMMARY_ENV, str(summary))
    monkeypatch.setenv(check_snapshot_age.MAX_AGE_ENV, "1")

    assert check_snapshot_age.main(["--manifest", str(manifest)]) == 0

    text = summary.read_text(encoding="utf-8")
    assert "cron có thể đã ngừng chạy" in text
