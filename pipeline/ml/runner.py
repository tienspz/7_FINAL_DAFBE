"""Assemble the reproducible ``ml_models.json`` artifact from a snapshot.

The ML layer consumes the *published* dashboard files, not in-memory objects:
that makes the artifact exactly rebuildable with ``python -m scripts.rebuild_ml``
and ties every model input to a SHA-256 recorded in the output.
"""

from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path
from typing import Any

import pandas as pd

from pipeline.ml.event_study import build_event_study
from pipeline.ml.features import add_forecast_features, build_quarter_panel
from pipeline.ml.models import (
    cluster_segments,
    detect_anomalies,
    evaluate_investment_growth,
    evaluate_revenue_forecast,
)

SCHEMA_VERSION = "2.3"
REQUIRED_FILES = ("manifest.json", "financials.json", "ai_analysis.json")
PRICE_TICKERS = ("MSFT", "GOOGL")

DEFAULT_CONFIG: dict[str, Any] = {
    "seed": 20261108,
    "forecast": {
        "min_train_quarters": 8,
        "test_quarters": 6,
        "gap": 1,
        "interval_level": 0.80,
        "bootstrap_iterations": 1000,
        "ridge_alphas": [0.01, 0.1, 1.0, 3.0, 10.0],
        "lasso_alphas": [0.0005, 0.001, 0.005, 0.01],
    },
    "growth": {
        "min_train_quarters": 6,
        "test_quarters": 7,
        "gap": 1,
        "bootstrap_iterations": 1000,
        "ridge_alphas": [0.1, 1.0, 3.0, 10.0],
        "lasso_alphas": [0.001, 0.005, 0.01],
    },
    "anomaly": {
        "contamination": 0.05,
        "n_estimators": 200,
        "window_trading_days": 1,
        "permutation_iterations": 10_000,
    },
    "clustering": {
        "k_min": 2,
        "k_max": 4,
        "min_cluster_size": 5,
        "n_init": 20,
        "stability_iterations": 200,
    },
    "event_study": {},  # defaults live in pipeline.ml.event_study
}


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _normalized_sha256(path: Path) -> str:
    body = path.read_bytes()
    if path.suffix.lower() == ".json":
        body = body.replace(b"\r\n", b"\n")
    return hashlib.sha256(body).hexdigest()


def _merged_config(config: dict[str, Any] | None) -> dict[str, Any]:
    merged = {key: value for key, value in DEFAULT_CONFIG.items() if key != "seed"}
    merged["seed"] = int(DEFAULT_CONFIG["seed"])
    for section, defaults in DEFAULT_CONFIG.items():
        if not isinstance(defaults, dict):
            continue
        supplied = (config or {}).get(section, {})
        merged[section] = {**defaults, **(supplied if isinstance(supplied, dict) else {})}
    if config and "seed" in config:
        merged["seed"] = int(config["seed"])
    return merged


def build_ml_payload_from_snapshot(
    web_data_dir: Path,
    config: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Read a published snapshot and return the complete ML payload.

    ``metadata`` lets the pipeline build the artifact before the new manifest is
    written, using the snapshot version and timestamps it is about to publish.
    """
    web_data_dir = Path(web_data_dir)
    missing = [name for name in REQUIRED_FILES if not (web_data_dir / name).is_file()]
    for ticker in PRICE_TICKERS:
        name = f"prices/{ticker}.json"
        if not (web_data_dir / name).is_file():
            missing.append(name)
    if missing:
        raise FileNotFoundError("Snapshot is missing: " + ", ".join(missing))

    manifest_path = web_data_dir / "manifest.json"
    manifest = _read_json(manifest_path) if manifest_path.is_file() else {}
    resolved = metadata or {}
    financials = _read_json(web_data_dir / "financials.json")
    ai_analysis = _read_json(web_data_dir / "ai_analysis.json")
    price_payloads = {
        ticker: _read_json(web_data_dir / f"prices/{ticker}.json")
        for ticker in PRICE_TICKERS
    }
    prices_by_ticker = {
        ticker: payload.get("rows", []) for ticker, payload in price_payloads.items()
    }
    # SPY is the event-study benchmark only; it is deliberately kept out of
    # PRICE_TICKERS so the anomaly model still sees exactly MSFT and GOOGL.
    benchmark_payload = (
        _read_json(web_data_dir / "prices/SPY.json")
        if (web_data_dir / "prices/SPY.json").is_file()
        else {}
    )
    spy_rows = benchmark_payload.get("rows", [])
    # QQQ is an optional second benchmark for the event-study sensitivity only.
    alternative_payload = (
        _read_json(web_data_dir / "prices/QQQ.json")
        if (web_data_dir / "prices/QQQ.json").is_file()
        else {}
    )
    alternative_rows = alternative_payload.get("rows", [])

    snapshot_version = resolved.get("snapshot_version") or manifest.get("snapshot_version")
    generated_at = resolved.get("generated_at") or manifest.get("generated_at")
    data_as_of = resolved.get("data_as_of") or manifest.get("data_as_of")
    if not snapshot_version:
        raise ValueError("manifest.json is missing snapshot_version")
    documents = {
        "financials.json": financials,
        "ai_analysis.json": ai_analysis,
        **{
            f"prices/{ticker}.json": payload
            for ticker, payload in price_payloads.items()
        },
    }
    for name, payload in documents.items():
        if payload.get("snapshot_version") != snapshot_version:
            raise ValueError(f"{name} belongs to a different snapshot")

    settings = _merged_config(config)
    seed = int(settings["seed"])

    panel = build_quarter_panel(financials)
    feature_panel = add_forecast_features(panel)

    forecast, forecast_model = evaluate_revenue_forecast(
        feature_panel, settings["forecast"], seed
    )
    growth_model = evaluate_investment_growth(
        feature_panel, settings["growth"], seed
    )
    anomalies = detect_anomalies(
        prices_by_ticker,
        ai_analysis.get("events", []),
        settings["anomaly"],
        seed,
    )
    segment_clusters = cluster_segments(
        financials, panel, settings["clustering"], seed
    )
    event_study_config = dict(settings["event_study"])
    event_study_config.setdefault("placebo_seed", seed)
    event_study = build_event_study(
        {**prices_by_ticker, "SPY": spy_rows, "QQQ": alternative_rows},
        ai_analysis.get("events", []),
        benchmark="SPY",
        config=event_study_config,
    )

    hash_inputs = [
        "financials.json",
        "ai_analysis.json",
        "prices/MSFT.json",
        "prices/GOOGL.json",
    ]
    if spy_rows:
        hash_inputs.append("prices/SPY.json")
    if alternative_rows:
        hash_inputs.append("prices/QQQ.json")
    input_hashes = {
        name: _normalized_sha256(web_data_dir / name) for name in hash_inputs
    }
    flagged_total = sum(
        int(company.get("flagged_days", 0))
        for company in anomalies["companies"].values()
        if company.get("available")
    )
    model_cards = [
        {
            "id": forecast_model["id"],
            "name": forecast_model["name"],
            "algorithm": forecast_model["selected"]["algorithm"],
            "hyperparameters": {"alpha": forecast_model["selected"]["alpha"]},
            "rows": forecast_model["metrics"]["n"],
            "primary_metric": "MAE (log)",
            "primary_value": forecast_model["metrics"]["mae_log"],
            "baseline_value": min(
                baseline["mae_log"] for baseline in forecast_model["baselines"].values()
            ),
            "extra": {
                "skill_vs_best_baseline": forecast_model["skill_vs_best_baseline"],
                "mape_percent": forecast_model["metrics"]["mape_percent"],
                "train_rows": forecast_model["rows"],
                "calibration_coverage": forecast_model["interval_coverage"],
                "residual_quantile": forecast_model["residual_quantile"],
            },
            "verdict": forecast_model["verdict"],
            "verdict_text": forecast_model["verdict_text"],
        },
        {
            "id": growth_model["id"],
            "name": growth_model["name"],
            "algorithm": growth_model["selected"]["algorithm"],
            "hyperparameters": {"alpha": growth_model["selected"]["alpha"]},
            "rows": growth_model["metrics"]["n"],
            "primary_metric": "MAE (growth, pp)",
            "primary_value": _round_metric(growth_model["metrics"]["mae"] * 100),
            "baseline_value": _round_metric(growth_model["baseline"]["mae"] * 100),
            "extra": {
                "skill_vs_persistence": growth_model["skill_vs_persistence"],
                "skill_vs_mean_growth": growth_model["skill_vs_mean_growth"],
                "directional_accuracy": growth_model["directional_accuracy"],
                "train_rows": growth_model["rows"],
            },
            "verdict": growth_model["verdict"],
            "verdict_text": growth_model["verdict_text"],
        },
        {
            "id": "anomaly_detection",
            "name": "Phát hiện ngày bất thường",
            "algorithm": "IsolationForest",
            "hyperparameters": {
                "contamination": anomalies["method"]["contamination"],
                "n_estimators": anomalies["method"]["n_estimators"],
            },
            "rows": sum(
                int(company.get("trading_days", 0))
                for company in anomalies["companies"].values()
                if company.get("available")
            ),
            "primary_metric": "p (hoán vị)",
            "primary_value": anomalies["event_overlap"]["p_value"],
            "baseline_value": 0.05,
            "extra": {
                "lift": anomalies["event_overlap"]["lift"],
                "hit_rate": anomalies["event_overlap"]["hit_rate"],
                "naive_hits": anomalies["event_overlap"]["baseline"]["observed_hits"],
                "mcnemar_p": anomalies["event_overlap"]["comparison"]["mcnemar_p"],
            },
            "verdict": anomalies["event_overlap"]["verdict"],
            "verdict_text": anomalies["event_overlap"]["verdict_text"],
        },
        {
            "id": "segment_clustering",
            "name": "Phân nhóm mảng kinh doanh",
            "algorithm": "KMeans",
            "hyperparameters": {"k": segment_clusters.get("k")},
            "rows": segment_clusters.get("observations", 0),
            "primary_metric": "silhouette",
            "primary_value": segment_clusters.get("silhouette"),
            "baseline_value": None,
            "extra": {
                "observations": segment_clusters.get("observations", 0),
                "stability_ari": segment_clusters.get("stability", {}).get("bootstrap_ari"),
            },
            "verdict": "descriptive"
            if segment_clusters.get("available")
            else "insufficient_data",
            "verdict_text": (
                "Phân cụm mô tả các mảng có hồ sơ tăng trưởng/tỷ trọng giống nhau."
                if segment_clusters.get("available")
                else "Không đủ quan sát mảng-quý để phân cụm."
            ),
        },
    ]

    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "snapshot_version": snapshot_version,
        "generated_at": generated_at,
        "data_as_of": data_as_of,
        "status": "experimental",
        "headline": _headline(forecast_model, anomalies, segment_clusters),
        "summary": {
            "forecast_companies": len(forecast["companies"]),
            "forecast_target_quarter": forecast["target_quarter"],
            "anomaly_flagged_days": flagged_total,
            "segment_observations": segment_clusters.get("observations", 0),
            "segment_clusters": segment_clusters.get("k"),
            "event_study_events": event_study["event_count"],
            "event_study_usable_events": event_study["usable_event_count"],
        },
        "inputs": {
            "rows": {
                "financial_quarters": int(len(financials.get("quarters", []))),
                "ai_events": int(len(ai_analysis.get("events", []))),
                "prices": {
                    **{ticker: int(len(rows)) for ticker, rows in prices_by_ticker.items()},
                    "SPY": int(len(spy_rows)),
                },
            },
            "sha256": input_hashes,
        },
        "environment": _environment(settings),
        "forecast": {**forecast, "model": forecast_model},
        "growth_analysis": growth_model,
        "anomalies": anomalies,
        "event_study": event_study,
        "segment_clusters": segment_clusters,
        "model_cards": model_cards,
        "warnings": _warnings(
            forecast_model, growth_model, anomalies, segment_clusters, event_study
        ),
    }
    return payload


def _round_metric(value: Any) -> float | None:
    return None if value is None else float(round(float(value), 4))


def _headline(
    forecast_model: dict[str, Any],
    anomalies: dict[str, Any],
    segment_clusters: dict[str, Any],
) -> dict[str, Any]:
    overlap = anomalies["event_overlap"]
    skill = forecast_model["skill_vs_best_baseline"]
    if forecast_model["verdict"] == "did_not_beat_baselines":
        forecast_text = (
            "Mô hình chưa vượt baseline carry-forward YoY; điểm dự báo dùng baseline, "
            "ML chỉ là challenger."
        )
    else:
        forecast_text = (
            f"Mô hình {forecast_model['selected']['name']} giảm "
            f"{abs(skill) * 100:.1f}% sai số so với baseline tốt nhất trên dữ liệu ngoài mẫu."
        )
    anomaly_text = (
        f"{overlap['observed_hits']}/{overlap['events']} sự kiện AI rơi vào cửa sổ bất thường "
        f"(gấp {overlap['lift']:.1f} lần ngẫu nhiên, p={overlap['p_value']:.3f}); "
        f"baseline |return| đơn giản cũng đạt {overlap['baseline']['observed_hits']}/{overlap['events']}."
        if overlap["events"]
        else "Chưa có sự kiện AI để đối chiếu với ngày bất thường."
    )
    cluster_text = (
        f"K-means chọn {segment_clusters['k']} cụm trên {segment_clusters['observations']} "
        f"quan sát mảng-quý (silhouette {segment_clusters['silhouette']:.2f}, "
        f"ARI bootstrap {segment_clusters['stability']['bootstrap_ari']:.2f})."
        if segment_clusters.get("available")
        else "Chưa đủ dữ liệu mảng để phân cụm."
    )
    return {
        "forecast_text": forecast_text,
        "anomaly_text": anomaly_text,
        "cluster_text": cluster_text,
        "primary_model": forecast_model["selected"]["name"],
        "forecast_skill_vs_best_baseline": skill,
        "anomaly_p_value": overlap["p_value"],
        "cluster_k": segment_clusters.get("k"),
    }


def _environment(settings: dict[str, Any]) -> dict[str, Any]:
    import numpy
    import sklearn

    return {
        "python": platform.python_version(),
        "scikit_learn": sklearn.__version__,
        "numpy": numpy.__version__,
        "pandas": pd.__version__,
        "seeds": {
            "global": int(settings["seed"]),
            "anomaly": int(settings["seed"]),
            "clustering": int(settings["seed"]),
        },
    }


def _warnings(
    forecast_model: dict[str, Any],
    growth_model: dict[str, Any],
    anomalies: dict[str, Any],
    segment_clusters: dict[str, Any],
    event_study: dict[str, Any],
) -> list[str]:
    warnings = [
        "Toàn bộ kết quả ML là tham khảo học thuật trên mẫu nhỏ; không phải khuyến nghị đầu tư.",
        "Không có kết luận nhân quả từ hệ số hồi quy, cụm K-means hay ngày bất thường.",
        f"Mô hình dự báo dùng {forecast_model['rows']} quan sát gộp hai công ty; "
        f"kiểm định rolling-origin chỉ có {forecast_model['protocol']['evaluation_points']} điểm.",
        f"Mô hình tăng trưởng dùng {growth_model['rows']} quan sát; "
        f"{growth_model['protocol']['evaluation_points']} điểm kiểm định, không vượt persistence.",
        f"Khoảng dự báo dùng phân vị thực nghiệm 80% của phần dư ngoài mẫu "
        f"(coverage backtest {forecast_model['interval_coverage'] * 100:.1f}%).",
        "Chọn alpha và báo cáo trên cùng các fold; chưa có nested CV vì mẫu quá nhỏ.",
        f"Isolation Forest gắn nhãn {anomalies['method']['contamination'] * 100:.0f}% ngày bất thường "
        "theo contamination — ngưỡng này là lựa chọn phân tích.",
        "Sự kiện AI chỉ là bối cảnh; kiểm định hoán vị trên 18 sự kiện có độ phân giải thô.",
        "Isolation Forest không vượt baseline |return| top 5% về số sự kiện bắt được.",
    ]
    warnings.append(
        "Event study dùng market model một nhân tố (SPY) trên "
        f"{event_study['event_count']} sự kiện; CAR chỉ là tương quan quanh sự kiện, "
        "không phải nhân quả hay khuyến nghị đầu tư."
    )
    placebo = event_study.get("placebo", {})
    if placebo.get("available"):
        warnings.append(
            f"Placebo dùng {placebo['iterations']} lần rút, mỗi lần {placebo['events_per_draw']} ngày "
            "ngẫu nhiên cùng mã; p-value một phía, đã hiệu chỉnh Holm cho 3 cửa sổ CAR."
        )
    independence = event_study.get("independence", {})
    if independence.get("available"):
        warnings.append(
            f"Chỉ {independence['event_count']}/{event_study.get('usable_event_count', 0)} "
            f"sự kiện không chồng lấn (> {independence['separation_sessions']} phiên); "
            "CAR trên tập đó được báo cáo riêng."
        )
    sensitivity = event_study.get("sensitivity", {})
    comparison = sensitivity.get("comparison", {}) if sensitivity.get("available") else {}
    if comparison:
        mean_same = comparison.get("mean_same_day")
        mean_next = comparison.get("mean_next_session")
        same_text = "—" if mean_same is None else f"{mean_same * 100:+.2f}%"
        next_text = "—" if mean_next is None else f"{mean_next * 100:+.2f}%"
        warnings.append(
            "Event study nhạy với quy ước ngày sự kiện: CAR [-1,+1] trung bình "
            f"{same_text} (same-day, p={comparison.get('p_same_day')}) so với "
            f"{next_text} (next-session, p={comparison.get('p_next_session')}); "
            "không nên đọc kết quả same-day như một phát hiện độc lập."
        )
    benchmark_sensitivity = event_study.get("benchmark_sensitivity", {})
    if benchmark_sensitivity.get("available"):
        benchmark_comparison = benchmark_sensitivity.get("comparison", {})
        primary_text = benchmark_comparison.get("mean_primary")
        alternative_text = benchmark_comparison.get("mean_alternative")
        primary_text = "—" if primary_text is None else f"{primary_text * 100:+.2f}%"
        alternative_text = (
            "—" if alternative_text is None else f"{alternative_text * 100:+.2f}%"
        )
        warnings.append(
            f"Đổi benchmark sang {benchmark_sensitivity['benchmark']}: CAR [-1,+1] trung bình "
            f"{alternative_text} so với {primary_text} với SPY."
        )
    if segment_clusters.get("available"):
        warnings.append(
            "Cụm mảng dựa trên 9 quý tăng trưởng mỗi mảng; không dùng để suy rộng ra ngoài mẫu."
        )
    return warnings
