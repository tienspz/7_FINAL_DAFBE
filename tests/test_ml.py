"""Tests for the ML layer: feature safety, determinism and payload contract."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from pipeline.ml.event_study import build_event_study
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
    "event_study": {"placebo_iterations": 150},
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
        "prices/SPY.json",
        "prices/QQQ.json",
    ):
        assert first["inputs"]["sha256"][name] == _sha256(DATA_DIR / name)
    assert first["schema_version"] == "2.3"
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


def _synthetic_prices(
    days: int = 150,
    alpha: float = 0.0004,
    beta: float = 1.5,
    bumps: dict[int, float] | None = None,
) -> tuple[dict[str, list[dict[str, Any]]], list[str]]:
    """Build benchmark/stock price rows whose market-model coefficients are known."""
    from datetime import date, timedelta

    bumps = bumps or {}
    calendar: list[str] = []
    cursor = date(2024, 1, 1)
    while len(calendar) < days:
        if cursor.weekday() < 5:
            calendar.append(cursor.isoformat())
        cursor += timedelta(days=1)
    benchmark_returns = [0.001 * np.sin(index / 3.0) for index in range(days)]
    stock_returns = [
        alpha + beta * value + bumps.get(index, 0.0)
        for index, value in enumerate(benchmark_returns)
    ]

    def to_rows(returns: list[float]) -> list[dict[str, Any]]:
        level = 100.0
        rows: list[dict[str, Any]] = []
        for index, value in enumerate(returns):
            level *= 1.0 + value
            rows.append({"date": calendar[index], "adj_close": level, "close": level})
        return rows

    return {
        "SPY": to_rows(benchmark_returns),
        "MSFT": to_rows(stock_returns),
    }, calendar


def _event(published: str, ticker: str = "MSFT") -> dict[str, Any]:
    return {
        "id": f"synthetic-{published}",
        "ticker": ticker,
        "title": "Synthetic event",
        "category": "test",
        "published_date": published,
        "review_status": "verified",
    }


def test_event_study_recovers_known_car_from_synthetic_prices():
    prices, calendar = _synthetic_prices(bumps={130: 0.02})
    result = build_event_study(prices, [_event(calendar[130])], benchmark="SPY")
    event = result["events"][0]
    assert event["status"] == "ok"
    assert event["event_date"] == calendar[130]
    assert event["estimation_obs"] == 100
    assert np.isclose(event["alpha"], 0.0004, atol=1e-6)
    assert np.isclose(event["beta"], 1.5, atol=1e-6)
    for label in ("-1,+1", "-5,+5", "0,+20"):
        assert np.isclose(event["car"][label], 0.02, atol=1e-9)
    assert result["summary"]["-1,+1"]["n"] == 1
    assert np.isclose(result["summary"]["-1,+1"]["mean"], 0.02, atol=1e-9)
    assert result["summary"]["-1,+1"]["positive_share"] == 1.0


def test_event_study_rolls_a_non_trading_date_to_the_next_session():
    from datetime import date, timedelta

    prices, calendar = _synthetic_prices(bumps={130: 0.02})
    friday = next(
        index
        for index in range(130, len(calendar))
        if date.fromisoformat(calendar[index]).weekday() == 4
    )
    saturday = (date.fromisoformat(calendar[friday]) + timedelta(days=1)).isoformat()
    assert saturday not in calendar
    result = build_event_study(prices, [_event(saturday)], benchmark="SPY")
    event = result["events"][0]
    assert event["status"] == "ok"
    assert event["event_date"] == calendar[friday + 1]
    assert event["event_date"] > saturday


def test_event_study_estimation_never_uses_event_window_returns():
    prices, calendar = _synthetic_prices(bumps={130: 0.02})
    baseline = build_event_study(prices, [_event(calendar[130])], benchmark="SPY")
    disturbed = _synthetic_prices(bumps={130: 0.02})
    # Replace everything from t=0 onwards with a wildly different path.
    for rows in disturbed[0].values():
        level = rows[129]["adj_close"]
        for index in range(130, len(rows)):
            rows[index]["adj_close"] = level * (1.0 + 0.05) ** (index - 129)
    after = build_event_study(disturbed[0], [_event(calendar[130])], benchmark="SPY")
    first, second = baseline["events"][0], after["events"][0]
    assert first["estimation_obs"] == second["estimation_obs"] == 100
    assert np.isclose(first["alpha"], second["alpha"], atol=1e-12)
    assert np.isclose(first["beta"], second["beta"], atol=1e-12)


def test_event_study_flags_insufficient_estimation_window_without_crashing():
    prices, calendar = _synthetic_prices()
    result = build_event_study(prices, [_event(calendar[10])], benchmark="SPY")
    event = result["events"][0]
    assert event["status"] == "insufficient_window"
    assert event["estimation_obs"] < 60
    assert event["car"]["-1,+1"] is None
    assert result["summary"]["-1,+1"]["n"] == 0
    assert result["available"] is True
    assert result["usable"] is False


def test_event_study_placebo_matches_zero_when_prices_follow_the_market_model():
    prices, calendar = _synthetic_prices()
    result = build_event_study(
        prices,
        [_event(calendar[130])],
        benchmark="SPY",
        config={"placebo_iterations": 50},
    )
    placebo = result["placebo"]
    assert placebo["available"] is True
    assert placebo["iterations"] == 50
    assert placebo["events_per_draw"] == 1
    for label in result["windows"]:
        distribution = placebo["windows"][label]
        assert distribution["draws"] == 50
        assert np.isclose(distribution["null_mean"], 0.0, atol=1e-9)
        assert distribution["p_value"] == 1.0


def test_event_study_placebo_flags_a_deliberate_event_window_bump():
    prices, calendar = _synthetic_prices(bumps={130: 0.02})
    result = build_event_study(
        prices,
        [_event(calendar[130])],
        benchmark="SPY",
        config={"placebo_iterations": 50},
    )
    distribution = result["placebo"]["windows"]["-1,+1"]
    assert distribution["observed"] == 0.02
    # Every placebo CAR is exactly 0 here, so the observed mean beats all draws.
    assert distribution["p_value"] == round(1 / 51, 4)
    assert distribution["null_p95"] == 0.0


def test_event_study_placebo_is_seeded_and_skips_sessions_near_real_events():
    prices, calendar = _synthetic_prices(bumps={130: 0.02})
    config = {"placebo_iterations": 20, "placebo_exclusion_sessions": 20}
    first = build_event_study(prices, [_event(calendar[130])], benchmark="SPY", config=config)
    second = build_event_study(prices, [_event(calendar[130])], benchmark="SPY", config=config)
    assert first["placebo"] == second["placebo"]
    eligible = first["placebo"]["eligible_sessions"]["MSFT"]
    total_sessions = len(calendar) - 1  # one return per session after the first
    assert 0 < eligible <= total_sessions - 2 * 20


def test_event_study_independence_keeps_only_separated_events():
    prices, calendar = _synthetic_prices()
    result = build_event_study(
        prices,
        [_event(calendar[130]), _event(calendar[140])],
        benchmark="SPY",
        config={"placebo_iterations": 20},
    )
    independence = result["independence"]
    assert result["usable_event_count"] == 2
    assert independence["available"] is True
    assert independence["separation_sessions"] == 20  # widest window [0,+20]
    assert independence["event_count"] == 1
    assert [row["event_date"] for row in independence["dropped_events"]] == [calendar[140]]
    assert independence["summary"]["-1,+1"]["n"] == 1
    assert independence["placebo"]["available"] is True


def test_event_study_holm_and_null_histogram():
    prices, calendar = _synthetic_prices(bumps={130: 0.02})
    result = build_event_study(
        prices,
        [_event(calendar[130])],
        benchmark="SPY",
        config={"placebo_iterations": 50, "placebo_histogram_bins": 10},
    )
    windows = result["placebo"]["windows"]
    near = windows["-1,+1"]
    assert near["p_value"] == round(1 / 51, 4)
    assert near["p_value_holm"] == round(3 / 51, 4)
    for stats in windows.values():
        assert stats["p_value_holm"] >= stats["p_value"]
        assert 0 < stats["p_value_holm"] <= 1
        histogram = stats["null_histogram"]
        assert histogram is not None
        assert len(histogram["counts"]) == 10
        assert len(histogram["bin_edges"]) == 11
        assert sum(histogram["counts"]) == stats["draws"] == 50


def test_event_study_placebo_absent_without_a_usable_event():
    prices, calendar = _synthetic_prices()
    result = build_event_study(prices, [_event(calendar[10])], benchmark="SPY")
    assert result["usable_event_count"] == 0
    assert result["placebo"]["available"] is False
    assert result["placebo"]["windows"] == {}


def test_event_study_bootstrap_ci_and_category_summary_are_deterministic():
    prices, calendar = _synthetic_prices(bumps={130: 0.02, 140: 0.01})
    events = [
        {**_event(calendar[130]), "category": "alpha"},
        {**_event(calendar[140]), "category": "beta"},
    ]
    config = {"placebo_iterations": 20, "bootstrap_iterations": 200}
    first = build_event_study(prices, events, benchmark="SPY", config=config)
    second = build_event_study(prices, events, benchmark="SPY", config=config)

    near = first["summary"]["-1,+1"]
    assert near["n"] == 2
    assert near["ci95_low"] <= near["mean"] <= near["ci95_high"]
    assert first["summary"] == second["summary"]
    assert first["sensitivity"] == second["sensitivity"]

    assert {row["category"] for row in first["categories"]} == {"alpha", "beta"}
    assert sum(row["event_count"] for row in first["categories"]) == 2
    assert first["sensitivity"]["available"] is True
    assert first["sensitivity"]["study"]["event_date_rule"] != first["method"]["event_date_rule"]
    assert first["sensitivity"]["study"]["usable_event_count"] == 2


def test_event_study_integrated_in_payload():
    payload = build_ml_payload_from_snapshot(DATA_DIR, FAST_CONFIG)
    study = payload["event_study"]
    assert study["available"] is True
    assert study["usable"] is True
    assert study["event_count"] == 18
    assert payload["summary"]["event_study_events"] == 18
    assert set(study["windows"]) == {"-1,+1", "-5,+5", "0,+20"}
    assert set(study["summary"]) == {"-1,+1", "-5,+5", "0,+20"}
    for label, stats in study["summary"].items():
        assert stats["n"] >= 1, label
        for key in ("mean", "median", "positive_share"):
            assert stats[key] is not None and np.isfinite(stats[key])
        if stats["n"] >= 2:
            assert np.isfinite(stats["ci95_low"])
            assert np.isfinite(stats["ci95_high"])
            assert stats["ci95_low"] <= stats["mean"] <= stats["ci95_high"]
    assert len(study["events"]) == 18
    for event in study["events"]:
        assert event["status"] in {"ok", "insufficient_window", "missing_price"}
        if event["status"] == "ok":
            assert study["estimation_window"]["end"] == -21
            assert event["estimation_obs"] >= 60
            assert all(np.isfinite(event["car"][label]) for label in study["windows"])
    placebo = study["placebo"]
    assert placebo["available"] is True
    assert placebo["iterations"] == FAST_CONFIG["event_study"]["placebo_iterations"]
    assert placebo["events_per_draw"] == study["usable_event_count"] == 18
    assert set(placebo["windows"]) == set(study["windows"])
    for label, distribution in placebo["windows"].items():
        assert distribution["draws"] == placebo["iterations"]
        assert 0 < distribution["p_value"] <= 1
        assert distribution["null_p05"] <= distribution["null_p95"]
        assert distribution["p_value_holm"] >= distribution["p_value"]
        assert distribution["p_value_holm"] <= 1
        histogram = distribution["null_histogram"]
        assert histogram is not None
        assert sum(histogram["counts"]) == distribution["draws"]
        assert len(histogram["bin_edges"]) == len(histogram["counts"]) + 1
    independence = study["independence"]
    assert independence["available"] is True
    assert independence["separation_sessions"] == 20
    assert 0 < independence["event_count"] <= study["usable_event_count"] == 18
    assert len(independence["dropped_events"]) == 18 - independence["event_count"]
    assert independence["placebo"]["available"] is True
    assert 0 < independence["placebo"]["windows"]["-1,+1"]["p_value"] <= 1
    assert payload["summary"]["event_study_usable_events"] == 18
    sensitivity = study["sensitivity"]
    assert sensitivity["available"] is True
    assert sensitivity["rule"] == "shift_event_one_trading_session_forward"
    assert sensitivity["study"]["usable_event_count"] == 18
    comparison = sensitivity["comparison"]
    assert comparison["sign_flip"] in {True, False}
    assert comparison["mean_same_day"] is not None
    assert comparison["mean_next_session"] is not None
    assert comparison["verdict"] in {"sensitive", "stable"}
    benchmark_sensitivity = study["benchmark_sensitivity"]
    assert benchmark_sensitivity["available"] is True
    assert benchmark_sensitivity["benchmark"] == "QQQ"
    assert benchmark_sensitivity["study"]["usable_event_count"] == 18
    assert benchmark_sensitivity["comparison"]["same_sign"] in {True, False}
    assert study["categories"]
    assert sum(item["event_count"] for item in study["categories"]) == 18
    assert {item["category"] for item in study["categories"]} == {
        event["category"] for event in study["events"] if event["status"] == "ok"
    }
    assert "event_study" not in {card["id"] for card in payload["model_cards"]}
    assert len(payload["model_cards"]) == 4
    assert payload["forecast"]["prediction_source"] == "growth_persistence"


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
