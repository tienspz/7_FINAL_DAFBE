#!/usr/bin/env python3
"""Warn when the published snapshot has not advanced for too long.

A healthy refresh republishes ``web/public/data/manifest.json`` almost
every hour: prices, filings and the dashboard handoff change on each crawl. When
that timestamp stops moving while the site still serves fine, the cron died
quietly - cron-job.org was disabled, the dispatch token expired, or the schedule
silently fell back to GitHub's ~3 runs a day.

This check only warns; it never fails a crawl run unless ``--strict`` is passed.
The default threshold is conservative for an hourly setup; the twice-daily crawl
passes ``--max-age-hours 16`` because its normal worst case is 15 hours. At least
missed before it speaks up, while GitHub's own delayed schedule (~8 hour median
gap) still trips it.

Usage:
    python -m scripts.check_snapshot_age
    python -m scripts.check_snapshot_age --max-age-hours 2 --strict
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "web" / "public" / "data" / "manifest.json"
DEFAULT_MAX_AGE_HOURS = 3.0
MAX_AGE_ENV = "AICOR_SNAPSHOT_ALERT_HOURS"
SUMMARY_ENV = "GITHUB_STEP_SUMMARY"


def parse_timestamp(value: Any) -> datetime | None:
    """Parse the manifest's ISO-8601 ``generated_at``; ``None`` when unusable."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def snapshot_age_hours(manifest: dict[str, Any], now: datetime) -> float | None:
    """Return hours since ``generated_at``; ``None`` when it is missing/invalid."""
    generated_at = parse_timestamp(manifest.get("generated_at"))
    if generated_at is None:
        return None
    return (now - generated_at).total_seconds() / 3600.0


def _utf8_console() -> None:
    """Keep Vietnamese messages printable in a Windows cp1252 terminal."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass


def _summary(line: str) -> None:
    path = os.environ.get(SUMMARY_ENV)
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except OSError:
        pass


def _warn(message: str) -> None:
    # ``::warning::`` renders as an annotation in GitHub Actions and stays
    # readable in a plain terminal.
    print(f"::warning::{message}")
    print(message, file=sys.stderr)
    _summary(f"- :warning: {message}")


def check(
    *,
    manifest_path: Path = MANIFEST_PATH,
    max_age_hours: float = DEFAULT_MAX_AGE_HOURS,
    now: datetime | None = None,
    strict: bool = False,
) -> int:
    """Return 0 for a fresh snapshot (or a warning), 1 only when ``strict``."""
    moment = now or datetime.now(timezone.utc)
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        _warn(f"Không đọc được snapshot manifest ({manifest_path}): {error}")
        return 1 if strict else 0
    if not isinstance(manifest, dict):
        _warn(f"Snapshot manifest không phải object JSON ({manifest_path}).")
        return 1 if strict else 0

    version = manifest.get("snapshot_version", "unknown")
    age = snapshot_age_hours(manifest, moment)
    if age is None:
        _warn(
            f"Snapshot {version} thiếu generated_at hợp lệ; không xác định được "
            "lần refresh gần nhất - kiểm tra cron và GitHub Actions."
        )
        return 1 if strict else 0

    threshold = float(max_age_hours)
    if age <= threshold:
        print(f"snapshot {version} cũ {age:.1f} giờ (ngưỡng {threshold:g} giờ)")
        _summary(f"- snapshot `{version}` cũ {age:.1f} giờ, trong ngưỡng {threshold:g} giờ")
        return 0

    _warn(
        f"Snapshot {version} đã cũ {age:.1f} giờ (ngưỡng {threshold:g} giờ): "
        "cron có thể đã ngừng chạy. Kiểm tra job cron-job.org "
        f"(python -m scripts.setup_cron_job --status) và run gần nhất của "
        "workflow data-crawl."
    )
    return 1 if strict else 0


def main(argv: list[str] | None = None) -> int:
    _utf8_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--max-age-hours",
        type=float,
        default=None,
        help=f"Alert threshold in hours (default {DEFAULT_MAX_AGE_HOURS:g}, "
        f"or ${MAX_AGE_ENV})",
    )
    parser.add_argument(
        "--manifest",
        default=str(MANIFEST_PATH),
        help="Manifest to inspect (default: web/public/data/manifest.json)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 when the snapshot is too old or unreadable",
    )
    args = parser.parse_args(argv)

    max_age = args.max_age_hours
    if max_age is None:
        raw = os.environ.get(MAX_AGE_ENV, "").strip()
        try:
            max_age = float(raw) if raw else DEFAULT_MAX_AGE_HOURS
        except ValueError:
            max_age = DEFAULT_MAX_AGE_HOURS
    return check(
        manifest_path=Path(args.manifest),
        max_age_hours=max_age,
        strict=args.strict,
    )


if __name__ == "__main__":
    raise SystemExit(main())
