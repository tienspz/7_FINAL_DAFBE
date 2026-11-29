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
from pipeline.util import atomic_write_text, write_json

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


def _content_checksum(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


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

    text = _encoded(payload)
    checksums = dict(manifest.get("checksums", {}))
    checksums[ARTIFACT] = _content_checksum(text)
    files = dict(manifest.get("files", {}))
    files["ml_models"] = ARTIFACT
    row_counts = dict(manifest.get("row_counts", {}))
    row_counts["ml_forecasts"] = payload["summary"]["forecast_companies"]
    row_counts["ml_anomaly_days"] = payload["summary"]["anomaly_flagged_days"]
    updated_manifest = {
        **manifest,
        "files": files,
        "checksums": checksums,
        "row_counts": row_counts,
    }
    encoded_manifest = _encoded(updated_manifest)

    write_json(web_data_dir / ARTIFACT, payload)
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
        current = _read_json(artifact_path) if artifact_path.is_file() else None
        manifest = _read_json(WEB_DATA_DIR / "manifest.json")
        expected = _content_checksum(_encoded(payload))
        if current == payload and manifest.get("checksums", {}).get(ARTIFACT) == expected:
            print(f"ML artifact is current: {payload['snapshot_version']}")
            return 0
        print(
            "ML artifact is stale; run python -m scripts.rebuild_ml to refresh.",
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
