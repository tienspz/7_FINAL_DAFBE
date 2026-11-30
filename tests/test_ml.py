"""Tests for the ML layer: feature safety, determinism and payload contract."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.ml.features import (
    add_forecast_features,
    build_quarter_panel,
    build_segment_observations,
    next_quarter_key,
    quarter_ordinal,
)
from pipeline.ml.models import _rolling_splits
from pipeline.ml.runner import build_ml_payload_from_snapshot

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "web" / "public" / "data"

FAST_CONFIG = {
    "seed": 20261108,
    "forecast": {
        "min_train_quarters": 8,
        "test_quarters": 4,
        "bootstrap_iterations": 100,
    },
    "growth": {
        "min_train_quarters": 6,
        "test_quarters": 5,
        "bootstrap_iterations": 100,
    },
    "anomaly": {"permutation_iterations": 200, "n_estimators": 60},
    "clustering": {"n_init": 10, "stability_iterations": 30},
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_quarter_keys_are_strict_and_monotone():
    assert quarter_ordinal("2022-Q1") == 2022 * 4
    assert quarter_ordinal("2022-Q4") == quarter_ordinal("2022-Q1") + 3
    assert next_quarter_key("2026-Q3") == "2026-Q4"
    assert next_quarter_key("2026-Q4") == "2027-Q1"
    with pytest.raises(ValueError):
        quarter_ordinal("2026-Q5")


def test_forecast_features_only_use_information_available_at_the_origin():
    financials = json.loads((DATA_DIR / "financials.json").read_text(encoding="utf-8"))
    panel = add_forecast_features(build_quarter_panel(financials))
    msft = panel[panel["ticker"] == "MSFT"].sort_values("ordinal").reset_index(drop=True)
    for index in range(2, len(msft) - 1):
        row = msft.iloc[index]
        assert np.isclose(row["lag1"], np.log(msft.iloc[index - 1]["revenue_musd"]))
        assert np.isclose(row["lag2"], np.log(msft.iloc[index - 2]["revenue_musd"]))
        assert np.isclose(
            row["target_log_revenue"], np.log(msft.iloc[index + 1]["revenue_musd"])
        )
    # The first rows cannot have a lag, and the last row cannot have a target.
    assert pd.isna(msft.iloc[0]["lag1"])
    assert pd.isna(msft.iloc[-1]["target_log_revenue"])


def test_rolling_splits_are_grouped_by_quarter_and_leave_a_gap():
    financials = json.loads((DATA_DIR / "financials.json").read_text(encoding="utf-8"))
    panel = add_forecast_features(build_quarter_panel(financials))
    splits = _rolling_splits(panel, minimum_train_quarters=6, test_quarters=4, gap_quarters=1)
    assert len(splits) == 4
    for train, test in splits:
        train_ordinals = panel.iloc[train]["ordinal"]
        test_ordinals = panel.iloc[test]["ordinal"]
        assert len(test_ordinals.unique()) == 1
        assert train_ordinals.max() <= test_ordinals.min() - 2
        assert train_ordinals.nunique() >= 6


def test_segment_growth_uses_the_same_quarter_of_the_previous_year():
    financials = json.loads((DATA_DIR / "financials.json").read_text(encoding="utf-8"))
    observations = build_segment_observations(financials)
    assert not observations.empty
    row = observations[
        (observations["ticker"] == "GOOGL")
        & (observations["segment_name"] == "Google Cloud")
        & (observations["calendar_key"] == "2026-Q2")
    ].iloc[0]
    previous = observations[
        (observations["ticker"] == "GOOGL")
        & (observations["segment_name"] == "Google Cloud")
        & (observations["calendar_key"] == "2025-Q2")
    ].iloc[0]
    assert np.isclose(row["growth"], row["value_musd"] / previous["value_musd"] - 1)
    assert 0 < row["share"] < 1


def test_ml_payload_is_deterministic_and_hashes_its_inputs():
    first = build_ml_payload_from_snapshot(DATA_DIR, FAST_CONFIG)
    second = build_ml_payload_from_snapshot(DATA_DIR, FAST_CONFIG)
    assert first == second
    for name in (
        "financials.json",
        "ai_analysis.json",
        "prices/MSFT.json",
        "prices/GOOGL.json",
    ):
        assert first["inputs"]["sha256"][name] == _sha256(DATA_DIR / name)
    assert first["schema_version"] == "2.1"
    assert first["status"] == "experimental"
    json.dumps(first)


def test_forecast_contract_and_interval_ordering():
    payload = build_ml_payload_from_snapshot(DATA_DIR, FAST_CONFIG)
    companies = payload["forecast"]["companies"]
    assert set(companies) == {"MSFT", "GOOGL"}
    assert payload["forecast"]["prediction_source"] == "growth_persistence"
    assert "growth_persistence" in payload["forecast"]["model"]["baselines"]
    for company in companies.values():
        lower, upper = company["interval_musd"]
        assert lower <= company["prediction_musd"] <= upper
        assert company["model_prediction_musd"] > 0
        assert company["prediction_source"] == "growth_persistence"
        assert company["target_quarter"] == next_quarter_key(company["origin_quarter"])
    assert all("baseline_musd" in row for row in payload["forecast"]["holdout"])
    assert payload["forecast"]["model"]["protocol"]["target"] == "yoy_log_growth"
    assert payload["forecast"]["model"]["protocol"]["evaluation_points"] == len(
        payload["forecast"]["holdout"]
    )
    assert 0.8 <= payload["forecast"]["calibration_coverage"] <= 1.0
    cards = {card["id"]: card for card in payload["model_cards"]}
    assert set(cards) == {
        "revenue_forecast",
        "investment_growth",
        "anomaly_detection",
        "segment_clustering",
    }
    assert cards["revenue_forecast"]["verdict"] in {
        "beat_all_baselines",
        "beat_some_baselines",
        "did_not_beat_baselines",
    }
    assert cards["investment_growth"]["verdict"] in {
        "beat_persistence",
        "did_not_beat_persistence",
    }


def test_anomaly_event_matches_agree_with_reported_hits():
    payload = build_ml_payload_from_snapshot(DATA_DIR, FAST_CONFIG)
    overlap = payload["anomalies"]["event_overlap"]
    assert overlap["events"] == payload["inputs"]["rows"]["ai_events"]
    assert overlap["observed_hits"] == sum(
        1 for match in overlap["matches"] if match["matched"]
    )
    assert 0 < overlap["p_value"] <= 1
    assert payload["anomalies"]["method"]["contamination"] == 0.05
    assert overlap["baseline"]["observed_hits"] == sum(
        1 for match in overlap["baseline_matches"] if match["matched"]
    )
    assert 0 <= overlap["comparison"]["mcnemar_p"] <= 1
    assert overlap["comparison"]["verdict"] in {
        "beats_naive",
        "not_better_than_naive",
    }


def test_segment_clusters_keep_each_segment_whole():
    payload = build_ml_payload_from_snapshot(DATA_DIR, FAST_CONFIG)
    clusters = payload["segment_clusters"]
    assert clusters["available"] is True
    assert 2 <= clusters["k"] <= 4
    assert len(clusters["assignments"]) == clusters["observations"]
    assert 0 <= clusters["stability"]["bootstrap_ari"] <= 1
    frame = pd.DataFrame(clusters["assignments"])
    for _, group in frame.groupby(["ticker", "segment_name", "segment_scheme"]):
        assert group["cluster"].nunique() == 1


def test_missing_snapshot_files_raise_before_running_models(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        build_ml_payload_from_snapshot(tmp_path, FAST_CONFIG)


def test_ml_runtime_dependencies_are_declared() -> None:
    """Every third-party module imported by the ML layer must be installable in CI.

    ``scikit-learn`` was imported by ``pipeline/ml`` while ``requirements.txt``
    only listed numpy/pandas, so the CI job failed on a clean checkout even
    though local runs passed with a globally installed scikit-learn.
    """
    import re

    modules = {
        "sklearn": "scikit-learn",
        "pandas": "pandas",
        "numpy": "numpy",
    }
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    declared = {
        re.split(r"[=<>!]", line.strip())[0].lower()
        for line in requirements.splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    imported: set[str] = set()
    for path in sorted((ROOT / "pipeline" / "ml").glob("*.py")):
        for name in re.findall(r"^(?:from|import)\s+([A-Za-z_][\w]*)", path.read_text(encoding="utf-8"), re.MULTILINE):
            imported.add(name)
    for module, package in modules.items():
        if module not in imported:
            continue
        assert package in declared, f"{package} is imported by pipeline/ml but missing from requirements.txt"


def test_rebuild_check_hashes_content_not_line_endings(tmp_path: Path, monkeypatch) -> None:
    """A CRLF checkout must not look stale next to the LF blob in git.

    Windows runs with ``core.autocrlf=true`` receive ``ml_models.json`` with CRLF
    while the committed blob and the manifest checksum use LF. Hashing the raw
    working-tree bytes made ``--check`` fail on correct data.
    """
    from scripts import rebuild_ml

    payload = json.loads((DATA_DIR / "ml_models.json").read_text(encoding="utf-8"))
    lf_text = rebuild_ml._encoded(payload)
    crlf_text = lf_text.replace("\n", "\r\n")
    assert rebuild_ml._content_checksum(lf_text) == rebuild_ml._content_checksum(crlf_text)

    checksum = rebuild_ml._content_checksum(lf_text)
    (tmp_path / "ml_models.json").write_bytes(crlf_text.encode("utf-8"))
    (tmp_path / "manifest.json").write_text(
        json.dumps({"checksums": {"ml_models.json": checksum}}), encoding="utf-8"
    )
    monkeypatch.setattr(rebuild_ml, "WEB_DATA_DIR", tmp_path)
    monkeypatch.setattr(
        rebuild_ml, "build_ml_payload_from_snapshot", lambda *args, **kwargs: payload
    )
    assert rebuild_ml.main(["--check"]) == 0


def test_rebuild_check_still_rejects_a_wrong_checksum(tmp_path: Path, monkeypatch) -> None:
    """Normalising newlines must not turn the check into a rubber stamp."""
    from scripts import rebuild_ml

    payload = json.loads((DATA_DIR / "ml_models.json").read_text(encoding="utf-8"))
    (tmp_path / "ml_models.json").write_text(
        rebuild_ml._encoded(payload), encoding="utf-8", newline="\n"
    )
    (tmp_path / "manifest.json").write_text(
        json.dumps({"checksums": {"ml_models.json": "sha256:" + "0" * 64}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(rebuild_ml, "WEB_DATA_DIR", tmp_path)
    monkeypatch.setattr(
        rebuild_ml, "build_ml_payload_from_snapshot", lambda *args, **kwargs: payload
    )
    assert rebuild_ml.main(["--check"]) == 1


def test_rebuild_check_ignores_interpreter_patch_version() -> None:
    """Cross-machine checks must not fail on a runtime version string alone."""
    from scripts.rebuild_ml import _comparable

    base = {"environment": {"python": "3.14.7", "numpy": "2.4.6"}, "value": 1}
    other = {"environment": {"python": "3.14.10", "numpy": "2.4.6"}, "value": 1}
    assert _comparable(base) == _comparable(other)

    changed = {"environment": {"python": "3.14.7", "numpy": "2.4.6"}, "value": 2}
    assert _comparable(base) != _comparable(changed)
