"""Check that enough published snapshots are still reachable (SPEC DP-07).

Each crawl publishes ``chore(data): refresh snapshot vYYYYMMDD.N`` and commits
``web/public/data/manifest.json``. Those commits are the rollback targets, so the
runbook requires at least ten of them to stay in ``main``'s history.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Iterable, Sequence

DEFAULT_MINIMUM = 10
MANIFEST_PATH = "web/public/data/manifest.json"
SNAPSHOT_SUBJECT = re.compile(r"refresh snapshot (v\d{8}\.\d+)")


def parse_snapshot_versions(subjects: Iterable[str]) -> list[str]:
    """Return snapshot versions in the order given, ignoring other subjects."""
    versions: list[str] = []
    for subject in subjects:
        match = SNAPSHOT_SUBJECT.search(subject or "")
        if match and match.group(1) not in versions:
            versions.append(match.group(1))
    return versions


def retention_status(
    versions: Sequence[str], minimum: int = DEFAULT_MINIMUM
) -> dict[str, object]:
    count = len(versions)
    return {
        "count": count,
        "minimum": minimum,
        "ok": count >= minimum,
        "versions": list(versions),
    }


def git_subjects(path: str = MANIFEST_PATH) -> list[str]:
    output = subprocess.run(
        ["git", "log", "--format=%s", "--", path],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [line for line in output.splitlines() if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min", type=int, default=DEFAULT_MINIMUM)
    parser.add_argument(
        "--log-file",
        type=Path,
        help="read commit subjects from a file instead of git log (one per line)",
    )
    args = parser.parse_args(argv)

    if args.log_file:
        subjects = args.log_file.read_text(encoding="utf-8").splitlines()
    else:
        subjects = git_subjects()
    status = retention_status(parse_snapshot_versions(subjects), args.min)
    print(json.dumps(status, ensure_ascii=False, indent=2))
    return 0 if status["ok"] else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
