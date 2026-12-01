from __future__ import annotations

from scripts import snapshot_history


def test_parse_snapshot_versions_reads_bot_subjects_only():
    subjects = [
        "chore(data): refresh snapshot v20261201.1 (2026-12-01 UTC) [skip ci]",
        "Bound the BT1 window by the snapshot date, not a frozen date",
        "chore(data): refresh snapshot v20261130.2 (2026-11-30 UTC) [skip ci]",
        "chore(data): refresh snapshot v20261201.1 (2026-12-01 UTC) [skip ci]",
    ]

    assert snapshot_history.parse_snapshot_versions(subjects) == [
        "v20261201.1",
        "v20261130.2",
    ]


def test_retention_status_requires_ten_snapshots():
    ten = [f"v2026110{index}.1" for index in range(9, -1, -1)]

    assert snapshot_history.retention_status(ten)["ok"] is True
    assert snapshot_history.retention_status(ten[:9])["ok"] is False
    assert snapshot_history.retention_status(ten[:9])["count"] == 9
    assert snapshot_history.retention_status(ten[:9])["minimum"] == 10


def test_cli_passes_with_ten_published_snapshots(tmp_path):
    log = tmp_path / "subjects.txt"
    log.write_text(
        "\n".join(
            f"chore(data): refresh snapshot v202611{day:02d}.1 [skip ci]"
            for day in range(10, 20)
        ),
        encoding="utf-8",
    )

    assert snapshot_history.main(["--log-file", str(log)]) == 0


def test_cli_fails_below_the_retention_minimum(tmp_path):
    log = tmp_path / "subjects.txt"
    log.write_text(
        "\n".join(
            f"chore(data): refresh snapshot v202611{day:02d}.1 [skip ci]"
            for day in range(10, 19)
        ),
        encoding="utf-8",
    )

    assert snapshot_history.main(["--log-file", str(log)]) == 1
    assert snapshot_history.main(["--log-file", str(log), "--min", "5"]) == 0
