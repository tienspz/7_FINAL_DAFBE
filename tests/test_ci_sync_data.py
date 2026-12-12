"""Regression coverage for semantic snapshot publishing."""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from scripts import ci_sync_data


def _configure_fixture(monkeypatch, tmp_path: Path) -> Path:
    data_file = tmp_path / "data" / "semantic.csv"
    data_file.parent.mkdir(parents=True)
    data_file.write_text("symbol,value\nAICOR,1\n", encoding="utf-8")
    monkeypatch.setattr(ci_sync_data, "ROOT", tmp_path)
    monkeypatch.setattr(ci_sync_data, "FINGERPRINT_PATH", tmp_path / ".github" / "aicor_fingerprint")
    monkeypatch.setattr(ci_sync_data, "LAST_COMMIT_PATH", tmp_path / ".github" / "aicor_last_commit")
    monkeypatch.setattr(ci_sync_data, "FINGERPRINT_CSV", ["data/semantic.csv"])
    monkeypatch.setattr(ci_sync_data, "FINGERPRINT_GLOBS", [])
    monkeypatch.setattr(
        ci_sync_data,
        "COMMIT_PATHS",
        ["data/semantic.csv", ".github/aicor_fingerprint", ".github/aicor_last_commit"],
    )
    return data_file


def test_changed_semantic_data_is_committed_even_if_today_already_has_commit(monkeypatch, tmp_path):
    data_file = _configure_fixture(monkeypatch, tmp_path)
    ci_sync_data._write_text(ci_sync_data.FINGERPRINT_PATH, ci_sync_data.compute_fingerprint())
    today = datetime.now(timezone.utc).date().isoformat()
    ci_sync_data._write_text(ci_sync_data.LAST_COMMIT_PATH, today)
    data_file.write_text("symbol,value\nAICOR,2\n", encoding="utf-8")

    commands: list[list[str]] = []

    def fake_run(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
        commands.append(args)
        return subprocess.CompletedProcess(args, 1 if args[:3] == ["git", "diff", "--cached"] else 0, "", "")

    monkeypatch.setattr(ci_sync_data, "_run", fake_run)

    assert ci_sync_data.commit(force=False) == 0
    assert ["git", "commit", "-m", f"chore(data): refresh snapshot unknown ({today} UTC) [skip ci]"] in commands
    assert ["git", "push", "origin", "HEAD:main"] in commands
    assert ci_sync_data._read_text(ci_sync_data.LAST_COMMIT_PATH) == today


def test_rejected_push_defers_to_a_newer_snapshot_already_published(monkeypatch, tmp_path):
    """Two crawl runs race; the loser must not fail when the winner is fresher."""
    data_file = _configure_fixture(monkeypatch, tmp_path)
    ci_sync_data._write_text(ci_sync_data.FINGERPRINT_PATH, "stale-fingerprint")
    data_file.write_text("symbol,value\nAICOR,9\n", encoding="utf-8")

    commands: list[list[str]] = []

    def fake_run(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
        commands.append(args)
        if args[:2] == ["git", "push"]:
            return subprocess.CompletedProcess(args, 1, "", "! [rejected] non-fast-forward")
        if args[:3] == ["git", "diff", "--cached"]:
            return subprocess.CompletedProcess(args, 1, "", "")
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(ci_sync_data, "_run", fake_run)
    monkeypatch.setattr(ci_sync_data, "_snapshot_generated_at", lambda: "2026-11-30T04:51:00Z")
    monkeypatch.setattr(
        ci_sync_data, "_remote_snapshot_generated_at", lambda: "2026-11-30T04:51:30Z"
    )

    assert ci_sync_data.commit(force=False) == 0
    assert ["git", "fetch", "origin", "main"] in commands
    # The newer remote snapshot is kept; no rebase of the losing commit.
    assert not any(args[:4] == ["git", "pull", "--rebase", "--autostash"] for args in commands)


def test_rejected_push_rebases_with_autostash_when_remote_is_older(monkeypatch, tmp_path):
    """A dirty tree after the commit must not block the retry, as it did on run 46355205065."""
    data_file = _configure_fixture(monkeypatch, tmp_path)
    ci_sync_data._write_text(ci_sync_data.FINGERPRINT_PATH, "stale-fingerprint")
    data_file.write_text("symbol,value\nAICOR,7\n", encoding="utf-8")

    commands: list[list[str]] = []
    pushes = {"count": 0}

    def fake_run(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
        commands.append(args)
        if args[:2] == ["git", "push"]:
            pushes["count"] += 1
            if pushes["count"] == 1:
                return subprocess.CompletedProcess(args, 1, "", "! [rejected]")
        if args[:3] == ["git", "diff", "--cached"]:
            return subprocess.CompletedProcess(args, 1, "", "")
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(ci_sync_data, "_run", fake_run)
    monkeypatch.setattr(ci_sync_data, "_snapshot_generated_at", lambda: "2026-11-30T05:00:00Z")
    monkeypatch.setattr(
        ci_sync_data, "_remote_snapshot_generated_at", lambda: "2026-11-30T04:00:00Z"
    )

    assert ci_sync_data.commit(force=False) == 0
    assert ["git", "pull", "--rebase", "--autostash", "origin", "main"] in commands
    assert pushes["count"] == 2


def test_rebase_onto_a_newer_snapshot_regenerates_reports_in_the_same_commit(monkeypatch, tmp_path):
    """After a rejected push the commit is rebased; its reports must follow the new base."""
    data_file = _configure_fixture(monkeypatch, tmp_path)
    ci_sync_data._write_text(ci_sync_data.FINGERPRINT_PATH, "stale-fingerprint")
    data_file.write_text("symbol,value\nAICOR,5\n", encoding="utf-8")

    commands: list[list[str]] = []
    pushes = {"count": 0}

    def fake_run(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
        commands.append(args)
        if args[:2] == ["git", "push"]:
            pushes["count"] += 1
            if pushes["count"] == 1:
                return subprocess.CompletedProcess(args, 1, "", "! [rejected]")
        if args[:3] == ["git", "diff", "--cached"]:
            return subprocess.CompletedProcess(args, 1, "", "")
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(ci_sync_data, "_run", fake_run)
    monkeypatch.setattr(ci_sync_data, "_snapshot_generated_at", lambda: "2026-12-06T07:30:00Z")
    monkeypatch.setattr(
        ci_sync_data, "_remote_snapshot_generated_at", lambda: "2026-12-06T07:00:00Z"
    )

    assert ci_sync_data.commit(force=False) == 0
    regenerate = [sys.executable, "-m", "scripts.build_reports"]
    rebase = ["git", "pull", "--rebase", "--autostash", "origin", "main"]
    amend = ["git", "commit", "--amend", "--no-edit"]
    assert commands.count(regenerate) == 2
    assert commands.index(rebase) < commands.index(amend)
    # The amend happens on the rebased, still-unpushed commit.
    second_push = max(index for index, args in enumerate(commands) if args[:2] == ["git", "push"])
    assert commands.index(amend) < second_push
    assert pushes["count"] == 2


def test_unchanged_semantic_data_does_not_create_a_commit(monkeypatch, tmp_path):
    _configure_fixture(monkeypatch, tmp_path)
    fingerprint = ci_sync_data.compute_fingerprint()
    ci_sync_data._write_text(ci_sync_data.FINGERPRINT_PATH, fingerprint)

    def unexpected_run(*args, **kwargs):
        raise AssertionError("git should not run when semantic data is unchanged")

    monkeypatch.setattr(ci_sync_data, "_run", unexpected_run)

    assert ci_sync_data.commit(force=False) == 0


def test_commit_regenerates_reports_before_staging_the_data_commit(monkeypatch, tmp_path):
    """The refresh commit must carry matching reports/, not the previous snapshot's."""
    data_file = _configure_fixture(monkeypatch, tmp_path)
    ci_sync_data._write_text(ci_sync_data.FINGERPRINT_PATH, "stale-fingerprint")
    data_file.write_text("symbol,value\nAICOR,3\n", encoding="utf-8")

    commands: list[list[str]] = []

    def fake_run(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
        commands.append(args)
        return subprocess.CompletedProcess(args, 1 if args[:3] == ["git", "diff", "--cached"] else 0, "", "")

    monkeypatch.setattr(ci_sync_data, "_run", fake_run)

    assert ci_sync_data.commit(force=False) == 0
    regenerate = [sys.executable, "-m", "scripts.build_reports"]
    assert regenerate in commands
    assert commands.index(regenerate) < commands.index(
        ["git", "add", "--", "data/semantic.csv", ".github/aicor_fingerprint", ".github/aicor_last_commit"]
    )


def test_generated_documents_are_part_of_the_data_commit():
    assert "reports" in ci_sync_data.COMMIT_PATHS
    assert "docs/course/REPORT.md" in ci_sync_data.COMMIT_PATHS


def test_failed_report_regeneration_blocks_the_data_commit(monkeypatch, tmp_path):
    data_file = _configure_fixture(monkeypatch, tmp_path)
    ci_sync_data._write_text(ci_sync_data.FINGERPRINT_PATH, "stale-fingerprint")
    data_file.write_text("symbol,value\nAICOR,4\n", encoding="utf-8")

    commands: list[list[str]] = []

    def fake_run(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
        commands.append(args)
        if args[1:] == ["-m", "scripts.build_reports"]:
            return subprocess.CompletedProcess(args, 1, "", "ValueError: snapshots disagree")
        return subprocess.CompletedProcess(args, 1 if args[:3] == ["git", "diff", "--cached"] else 0, "", "")

    monkeypatch.setattr(ci_sync_data, "_run", fake_run)

    assert ci_sync_data.commit(force=False) == 1
    assert not any(args[:2] == ["git", "add"] for args in commands)
    assert not any(args[:2] == ["git", "commit"] for args in commands)


def test_sync_log_metadata_does_not_change_semantic_fingerprint(monkeypatch, tmp_path):
    _configure_fixture(monkeypatch, tmp_path)
    monkeypatch.setattr(ci_sync_data, "FINGERPRINT_CSV", [])
    log = tmp_path / "data" / "verified" / "sync_log.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text('{"run_id":"run-one","fetched_at":"2026-11-08T10:00:00Z"}\n', encoding="utf-8")
    before = ci_sync_data.compute_fingerprint()

    log.write_text('{"run_id":"run-two","fetched_at":"2026-11-08T11:00:00Z"}\n', encoding="utf-8")

    assert ci_sync_data.compute_fingerprint() == before
