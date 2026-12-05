"""Rebuild ``ml_models.json`` from the published snapshot without network access.

Mirrors ``scripts/rebuild_stats.py``: the inputs come from ``web/public/data``
and are verified against the manifest checksums, so the ML artifact can be
regenerated deterministically and its manifest checksum refreshed.

Usage:
    python -m scripts.rebuild_ml
    python -m scripts.rebuild_ml --check
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from pipeline.config import WEB_DATA_DIR, load_yaml
from pipeline.ml.runner import build_ml_payload_from_snapshot
from pipeline.util import atomic_write_text, json_safe, write_json

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VERIFIED_MANIFEST = PROJECT_ROOT / "data" / "verified" / "manifest.json"
ARTIFACT = "ml_models.json"


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def _encoded(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def _normalized_newlines(text: str) -> str:
    """Return ``text`` with CRLF and lone CR folded to LF.

    A git checkout on Windows with ``core.autocrlf=true`` rewrites every LF to
    CRLF in the working tree while the stored blob keeps LF, so hashing the raw
    bytes made ``--check`` report a stale artifact even though the committed
    file matched the manifest. The checksum is over content, not line endings.
    """
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _content_checksum(text: str) -> str:
    normalized = _normalized_newlines(text)
    return "sha256:" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()


# Fields that vary by machine but say nothing about the models themselves.
_RUNTIME_FIELDS = ("python",)


def _comparable(payload: dict[str, Any]) -> dict[str, Any]:
    """Drop runtime-only metadata before comparing two builds of one snapshot.

    The interpreter patch version differs between a laptop and the CI runner, so
    comparing it made every cross-machine ``--check`` report a false stale
    artifact even when each model output was identical.
    """
    clone = json.loads(json.dumps(payload, ensure_ascii=False))
    environment = clone.get("environment")
    if isinstance(environment, dict):
        for name in _RUNTIME_FIELDS:
            environment.pop(name, None)
    return clone


def refresh_snapshot(
    web_data_dir: Path = WEB_DATA_DIR,
    verified_dir: Path | None = None,
    ml_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    verified_manifest_path = (
        verified_dir / "manifest.json" if verified_dir is not None else VERIFIED_MANIFEST
    )
    manifest = _read_json(web_data_dir / "manifest.json")
    if verified_manifest_path.is_file():
        verified_manifest = _read_json(verified_manifest_path)
        for field in ("snapshot_version", "run_id", "data_as_of", "generated_at"):
            if verified_manifest.get(field) != manifest.get(field):
                raise ValueError(
                    f"Verified manifest does not match dashboard manifest: {field}"
                )

    config = ml_config if ml_config is not None else load_yaml("thresholds.yaml").get("ml")
    payload = build_ml_payload_from_snapshot(web_data_dir, config)
    if payload.get("snapshot_version") != manifest.get("snapshot_version"):
        raise ValueError("ML payload snapshot does not match the manifest")

    # Hash exactly the bytes that are written. Serializing once for the checksum
    # and again inside write_json produced a manifest checksum that did not match
    # the published file.
    text = _encoded(json_safe(payload))
    checksums = dict(manifest.get("checksums", {}))
    checksums[ARTIFACT] = _content_checksum(text)
    files = dict(manifest.get("files", {}))
    files["ml_models"] = ARTIFACT
    row_counts = dict(manifest.get("row_counts", {}))
    row_counts["ml_forecasts"] = payload["summary"]["forecast_companies"]
    row_counts["ml_anomaly_days"] = payload["summary"]["anomaly_flagged_days"]
    row_counts["ml_event_study_events"] = payload["summary"]["event_study_events"]
    updated_manifest = {
        **manifest,
        "files": files,
        "checksums": checksums,
        "row_counts": row_counts,
    }
    encoded_manifest = _encoded(updated_manifest)

    atomic_write_text(web_data_dir / ARTIFACT, text)
    atomic_write_text(web_data_dir / "manifest.json", encoded_manifest)
    if verified_manifest_path.is_file():
        atomic_write_text(verified_manifest_path, encoded_manifest)
    return updated_manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Rebuild the ML artifact from the current published snapshot"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the artifact and its manifest checksum without writing files",
    )
    args = parser.parse_args(argv)

    artifact_path = WEB_DATA_DIR / ARTIFACT
    if args.check:
        payload = build_ml_payload_from_snapshot(
            WEB_DATA_DIR, load_yaml("thresholds.yaml").get("ml")
        )
        manifest = _read_json(WEB_DATA_DIR / "manifest.json")
        if not artifact_path.is_file():
            print(
                "ML artifact is missing; run python -m scripts.rebuild_ml",
                file=sys.stderr,
            )
            return 1
        # Decode raw bytes (no universal-newline translation) and let
        # ``_content_checksum`` normalise line endings, so a CRLF checkout and
        # the LF blob in git produce the same digest.
        artifact_text = artifact_path.read_bytes().decode("utf-8")
        current = _read_json(artifact_path)
        manifest_checksum = manifest.get("checksums", {}).get(ARTIFACT)
        file_checksum = _content_checksum(artifact_text)
        content_matches = _comparable(current) == _comparable(payload)
        checksum_matches = manifest_checksum == file_checksum
        if content_matches and checksum_matches:
            print(f"ML artifact is current: {payload['snapshot_version']}")
            return 0
        reasons: list[str] = []
        if not content_matches:
            reasons.append("model inputs or outputs changed")
        if not checksum_matches:
            reasons.append(
                f"manifest checksum {manifest_checksum!r} != file {file_checksum!r}"
            )
        print(
            "ML artifact is stale (" + "; ".join(reasons) + "); "
            "run python -m scripts.rebuild_ml to refresh.",
            file=sys.stderr,
        )
        return 1

    manifest = refresh_snapshot()
    payload = _read_json(artifact_path)
    print(
        json.dumps(
            {
                "snapshot_version": payload["snapshot_version"],
                "forecast_model": payload["headline"]["primary_model"],
                "forecast_skill": payload["headline"]["forecast_skill_vs_best_baseline"],
                "anomaly_p_value": payload["headline"]["anomaly_p_value"],
                "clusters": payload["headline"]["cluster_k"],
                "manifest_checksum": manifest["checksums"][ARTIFACT],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
