"""Deterministic ML models over the published AICOR snapshot.

Small-sample discipline used throughout:

* every reported score is out-of-sample from a rolling-origin expanding window
  over *calendar quarters* (never a random split and never a pooled row split);
* the naive baselines are scored on exactly the same rows as the candidates;
* hyperparameters are chosen only from those folds, then the winning estimator
  is refitted on all rows for the single next-quarter forecast;
* randomness is seeded and inputs are hashed, so a rebuild is reproducible.

The sample is deliberately small (19 quarters per company), so the artifact
reports what the data can support instead of tuning until a number looks good.
"""

from __future__ import annotations

import math
from math import comb
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import Lasso, Ridge
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from pipeline.ml.features import (
    ANOMALY_FEATURES,
    FORECAST_FEATURES,
    GROWTH_FEATURES,
    build_daily_features,
    build_segment_observations,
    forecast_matrix,
    forecast_origin_rows,
    growth_matrix,
    next_quarter_key,
)

LINEAR_MAX_ITER = 50_000


def _round(value: float, digits: int = 6) -> float:
    return float(round(float(value), digits))


def _mae(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.mean(np.abs(actual - predicted)))


def _regression_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, Any]:
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    residuals = predicted - actual
    actual_level = np.exp(actual)
    predicted_level = np.exp(predicted)
    ss_res = float(np.sum(residuals**2))
    ss_tot = float(np.sum((actual - actual.mean()) ** 2))
    return {
        "n": int(actual.size),
        "mae_log": _round(np.mean(np.abs(residuals))),
        "rmse_log": _round(math.sqrt(float(np.mean(residuals**2)))),
        "r2_log": None if ss_tot == 0 else _round(1.0 - ss_res / ss_tot),
        "mape_percent": _round(
            float(np.mean(np.abs(predicted_level - actual_level) / actual_level)) * 100,
            3,
        ),
        "bias_log": _round(float(np.mean(residuals))),
    }


def _linear_candidates(
    ridge_alphas: list[float], lasso_alphas: list[float]
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for alpha in ridge_alphas:
        candidates.append(
            {
                "name": f"ridge_alpha_{alpha:g}",
                "algorithm": "Ridge",
                "alpha": _round(alpha),
                "estimator": make_pipeline(StandardScaler(), Ridge(alpha=float(alpha))),
            }
        )
    for alpha in lasso_alphas:
        candidates.append(
            {
                "name": f"lasso_alpha_{alpha:g}",
                "algorithm": "Lasso",
                "alpha": _round(alpha),
                "estimator": make_pipeline(
                    StandardScaler(),
                    Lasso(alpha=float(alpha), max_iter=LINEAR_MAX_ITER),
                ),
            }
        )
    return candidates


def _rolling_splits(
    data: pd.DataFrame,
    minimum_train_quarters: int,
    test_quarters: int,
    gap_quarters: int = 1,
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Expanding-window splits over calendar quarters, not pooled rows.

    A pooled row split can leave one company in the training set for the same
    quarter that the other company is being scored on. Grouping by ordinal and
    enforcing a one-quarter gap removes that optimistic bias.
    """
    ordinals = np.sort(data["ordinal"].unique())
    if len(ordinals) < int(minimum_train_quarters) + int(gap_quarters) + 1:
        raise ValueError(
            "Not enough quarters for rolling-origin validation: "
            f"{len(ordinals)} quarters"
        )
    values = data["ordinal"].to_numpy()
    selected = ordinals[-int(test_quarters) :]
    splits: list[tuple[np.ndarray, np.ndarray]] = []
    for ordinal in selected:
        train = np.flatnonzero(values <= ordinal - 1 - int(gap_quarters))
        test = np.flatnonzero(values == ordinal)
        if len(test) == 0:
            continue
        if (
            len(train) == 0
            or data.iloc[train]["ordinal"].nunique() < int(minimum_train_quarters)
        ):
            continue
        splits.append((train, test))
    if len(splits) < 2:
        raise ValueError("Not enough rolling-origin folds")
    return splits


def _cross_validate(
    estimator: Any,
    matrix: np.ndarray,
    target: np.ndarray,
    splits: list[tuple[np.ndarray, np.ndarray]],
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    out_of_fold = np.full(len(target), np.nan)
    folds: list[dict[str, Any]] = []
    for number, (train, test) in enumerate(splits, start=1):
        model = clone(estimator)
        model.fit(matrix[train], target[train])
        prediction = model.predict(matrix[test])
        out_of_fold[test] = prediction
        folds.append(
            {
                "fold": number,
                "train_rows": int(len(train)),
                "test_rows": int(len(test)),
                "test_first_quarter": None,
                "test_last_quarter": None,
                "mae_log": _round(_mae(target[test], prediction)),
            }
        )
    return out_of_fold, folds


def _attach_fold_quarters(
    folds: list[dict[str, Any]],
    data: pd.DataFrame,
    splits: list[tuple[np.ndarray, np.ndarray]],
) -> None:
    for fold, (_, test) in zip(folds, splits):
        fold["test_first_quarter"] = str(data.iloc[int(test[0])]["calendar_key"])
        fold["test_last_quarter"] = str(data.iloc[int(test[-1])]["calendar_key"])


def _coefficients(
    estimator: Any,
    features: list[str],
    intervals: dict[str, tuple[float, float]] | None = None,
    stability: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Standardized linear coefficients with optional uncertainty metadata."""
    final = estimator[-1] if hasattr(estimator, "__getitem__") else estimator
    values = getattr(final, "coef_", None)
    if values is None:
        return []
    pairs: list[dict[str, Any]] = []
    for feature, value in zip(features, np.ravel(values)):
        row: dict[str, Any] = {
            "feature": feature,
            "coefficient": _round(float(value)),
        }
        if intervals and feature in intervals:
            low, high = intervals[feature]
            row["ci_low"] = _round(float(low))
            row["ci_high"] = _round(float(high))
        if stability and feature in stability:
            row["sign_stability"] = _round(float(stability[feature]), 3)
        pairs.append(row)
    return sorted(pairs, key=lambda item: (-abs(item["coefficient"]), item["feature"]))


def _bootstrap_coefficient_intervals(
    estimator: Any,
    matrix: np.ndarray,
    target: np.ndarray,
    groups: np.ndarray,
    features: list[str],
    seed: int,
    iterations: int = 1000,
    level: float = 0.90,
) -> dict[str, tuple[float, float]]:
    """Block-bootstrap by quarter: resample whole quarters, not individual rows."""
    unique = np.sort(np.unique(groups))
    rows_by_group = {int(group): np.flatnonzero(groups == group) for group in unique}
    rng = np.random.default_rng(seed)
    draws: list[np.ndarray] = []
    for _ in range(int(iterations)):
        sampled = rng.choice(unique, size=len(unique), replace=True)
        index = np.concatenate([rows_by_group[int(group)] for group in sampled])
        fitted = clone(estimator).fit(matrix[index], target[index])
        draws.append(np.ravel(fitted[-1].coef_))
    values = np.asarray(draws)
    tail = (1.0 - float(level)) / 2.0
    low, high = np.percentile(values, [tail * 100, (1 - tail) * 100], axis=0)
    return {
        feature: (float(low[index]), float(high[index]))
        for index, feature in enumerate(features)
    }


def _coefficient_stability(
    estimator: Any,
    matrix: np.ndarray,
    target: np.ndarray,
    splits: list[tuple[np.ndarray, np.ndarray]],
    features: list[str],
) -> dict[str, float]:
    """Share of folds whose coefficient has the same sign as the full fit."""
    full = clone(estimator).fit(matrix, target)
    full_signs = np.sign(np.ravel(full[-1].coef_))
    matches: list[np.ndarray] = []
    for train, _ in splits:
        fitted = clone(estimator).fit(matrix[train], target[train])
        matches.append(np.sign(np.ravel(fitted[-1].coef_)) == full_signs)
    return {
        feature: float(np.mean([match[index] for match in matches]))
        for index, feature in enumerate(features)
    }


def _select(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    return min(candidates, key=lambda item: (item["metrics"]["mae_log"], item["name"]))


def _forecast_verdict(skills: dict[str, float | None]) -> tuple[str, str]:
    wins = sum(1 for value in skills.values() if value is not None and value > 0)
    if wins == len(skills):
        return (
            "beat_all_baselines",
            "Mô hình vượt cả bốn baseline naive trên dữ liệu kiểm định ngoài mẫu.",
        )
    if wins:
        return (
            "beat_some_baselines",
            "Mô hình chỉ vượt một phần baseline naive; chưa đủ bằng chứng để ưu tiên.",
        )
    return (
        "did_not_beat_baselines",
        "Mô hình không vượt baseline naive; dự báo chỉ dùng để tham khảo.",
    )


def evaluate_revenue_forecast(
    panel: pd.DataFrame, config: dict[str, Any], seed: int
) -> tuple[dict[str, Any], dict[str, Any]]:
    """One-quarter-ahead revenue forecast with honest out-of-sample scoring.

    The target is **YoY log growth**, not the log level. At 19 quarters the
    level is dominated by a rising trend, while YoY growth is closer to
    stationary. The level is reconstructed with the known revenue of the same
    quarter one year earlier, so no future information is used.
    """
    data, matrix, target_level = forecast_matrix(panel, FORECAST_FEATURES)
    data = data.reset_index(drop=True)
    seasonal_base = data["seasonal_base"].to_numpy(dtype=float)
    target_growth = target_level - seasonal_base
    row_count = len(data)

    minimum_train = int(config.get("min_train_quarters", 8))
    test_quarters = int(config.get("test_quarters", 6))
    gap = int(config.get("gap", 1))
    splits = _rolling_splits(data, minimum_train, test_quarters, gap)
    candidates = _linear_candidates(
        list(config.get("ridge_alphas", [0.01, 0.1, 1.0, 3.0, 10.0])),
        list(config.get("lasso_alphas", [0.0005, 0.001, 0.005, 0.01])),
    )

    evaluated: list[dict[str, Any]] = []
    for candidate in candidates:
        out_of_fold_growth, folds = _cross_validate(
            candidate["estimator"], matrix, target_growth, splits
        )
        mask = ~np.isnan(out_of_fold_growth)
        out_of_fold_level = out_of_fold_growth[mask] + seasonal_base[mask]
        metrics = _regression_metrics(target_level[mask], out_of_fold_level)
        evaluated.append(
            {
                "name": candidate["name"],
                "algorithm": candidate["algorithm"],
                "alpha": candidate["alpha"],
                "metrics": metrics,
                "growth_mae": _round(_mae(target_growth[mask], out_of_fold_growth[mask])),
                "folds": folds,
                "_oof": out_of_fold_growth,
            }
        )
        _attach_fold_quarters(folds, data, splits)

    best = _select(evaluated)
    mask = ~np.isnan(best["_oof"])
    evaluation_rows = data.loc[mask].reset_index(drop=True)
    out_of_fold_level = best["_oof"][mask] + seasonal_base[mask]

    for fold, (_, test) in zip(best["folds"], splits):
        fold["mae_log"] = _round(_mae(target_level[test], best["_oof"][test] + seasonal_base[test]))

    mean_growth_level = np.full(len(data), np.nan)
    for train, test in splits:
        mean_growth_level[test] = target_growth[train].mean() + seasonal_base[test]

    # Carry forward the current YoY growth into next quarter. This is the
    # strongest naive benchmark for a growth target and must be reported.
    growth_persistence_level = seasonal_base + np.log1p(
        data["revenue_growth_yoy"].to_numpy(dtype=float)
    )

    baselines = {
        "seasonal_naive": _regression_metrics(
            target_level[mask], seasonal_base[mask]
        ),
        "last_quarter_naive": _regression_metrics(
            target_level[mask], data.loc[mask, "log_lag1"].to_numpy(dtype=float)
        ),
        "mean_growth_naive": _regression_metrics(
            target_level[mask], mean_growth_level[mask]
        ),
        "growth_persistence": _regression_metrics(
            target_level[mask], growth_persistence_level[mask]
        ),
    }
    best_baseline_name = min(
        baselines, key=lambda name: (baselines[name]["mae_log"], name)
    )
    best_baseline_mae = baselines[best_baseline_name]["mae_log"]
    skills = {
        name: _round(1 - best["metrics"]["mae_log"] / values["mae_log"], 4)
        for name, values in baselines.items()
    }
    skill_vs_best = _round(1 - best["metrics"]["mae_log"] / best_baseline_mae, 4)
    verdict_code, verdict_text = _forecast_verdict(skills)
    if skill_vs_best <= 0:
        verdict_code = "did_not_beat_baselines"
        verdict_text = (
            f"Mô hình không vượt baseline tốt nhất ({best_baseline_name}); "
            "điểm dự báo xuất bản dùng baseline, ML chỉ là challenger."
        )

    final_estimator = clone(
        next(c for c in candidates if c["name"] == best["name"])["estimator"]
    )
    final_estimator.fit(matrix, target_growth)

    final_coefficients = _coefficients(
        final_estimator,
        FORECAST_FEATURES,
        intervals=_bootstrap_coefficient_intervals(
            final_estimator,
            matrix,
            target_growth,
            data["ordinal"].to_numpy(dtype=int),
            FORECAST_FEATURES,
            seed + 11,
            iterations=int(config.get("bootstrap_iterations", 1000)),
        ),
        stability=_coefficient_stability(
            final_estimator, matrix, target_growth, splits, FORECAST_FEATURES
        ),
    )

    residuals = out_of_fold_level - target_level[mask]
    sigma = float(np.sqrt(np.mean(residuals**2)))
    interval_level = float(config.get("interval_level", 0.80))
    # "higher" guarantees at least the nominal empirical coverage on a small
    # calibration set; the default linear interpolation can fall below 80%.
    half_width = float(
        np.quantile(np.abs(residuals), interval_level, method="higher")
    )
    if not math.isfinite(half_width) or half_width <= 0:
        half_width = float(np.max(np.abs(residuals)))
    calibration_coverage = float(np.mean(np.abs(residuals) <= half_width))

    baseline_residuals = growth_persistence_level[mask] - target_level[mask]
    baseline_sigma = float(np.sqrt(np.mean(baseline_residuals**2)))
    baseline_half_width = float(
        np.quantile(np.abs(baseline_residuals), interval_level, method="higher")
    )
    if not math.isfinite(baseline_half_width) or baseline_half_width <= 0:
        baseline_half_width = float(np.max(np.abs(baseline_residuals)))
    baseline_coverage = float(
        np.mean(np.abs(baseline_residuals) <= baseline_half_width)
    )

    origins = forecast_origin_rows(panel)
    companies: dict[str, Any] = {}
    holdout_rows: list[dict[str, Any]] = []
    for row in origins.itertuples():
        if row.ticker not in {"MSFT", "GOOGL"}:
            continue
        features = np.array(
            [[getattr(row, name) for name in FORECAST_FEATURES]], dtype=float
        )
        growth_prediction = float(final_estimator.predict(features)[0])
        model_log = growth_prediction + float(row.seasonal_base)
        model_musd = math.exp(model_log)
        baseline_growth = float(row.revenue_growth_yoy)
        baseline_log = float(row.seasonal_base) + math.log1p(baseline_growth)
        baseline_musd = math.exp(baseline_log)
        lower_musd = math.exp(baseline_log - baseline_half_width)
        upper_musd = math.exp(baseline_log + baseline_half_width)
        companies[str(row.ticker)] = {
            "origin_quarter": str(row.calendar_key),
            "target_quarter": next_quarter_key(str(row.calendar_key)),
            "last_actual_musd": _round(float(row.revenue_musd), 3),
            "prediction_musd": _round(baseline_musd, 3),
            "model_prediction_musd": _round(model_musd, 3),
            "prediction_source": "growth_persistence",
            "interval_musd": [_round(lower_musd, 3), _round(upper_musd, 3)],
            "interval_level": interval_level,
            "prediction_growth_yoy": _round(baseline_growth, 6),
            "model_growth_yoy": _round(math.expm1(growth_prediction), 6),
        }

    # Use positional arrays: evaluation_rows was reset, so labels cannot drift.
    holdout_rows = []
    for position, (_, row) in enumerate(evaluation_rows.iterrows()):
        holdout_rows.append(
            {
                "ticker": str(row["ticker"]),
                "calendar_key": str(row["calendar_key"]),
                "actual_musd": _round(float(np.exp(target_level[mask][position])), 3),
                "prediction_musd": _round(float(np.exp(out_of_fold_level[position])), 3),
                "baseline_musd": _round(
                    float(np.exp(growth_persistence_level[mask][position])), 3
                ),
            }
        )

    forecast = {
        "target": "revenue",
        "unit": "million USD",
        "horizon": "1 quarter",
        "target_quarter": next(iter(companies.values()))["target_quarter"]
        if companies
        else None,
        "origin_quarter": next(iter(companies.values()))["origin_quarter"]
        if companies
        else None,
        "companies": companies,
        "holdout": holdout_rows,
        "prediction_source": best_baseline_name,
        "challenger": best["name"],
        "interval_method": (
            f"Khoảng dự báo {int(interval_level * 100)}% dùng phân vị thực nghiệm của "
            "|phần dư| ngoài mẫu của baseline carry-forward YoY trong log space; "
            "không giả định phân phối chuẩn."
        ),
        "sigma_log": _round(baseline_sigma),
        "residual_quantile": _round(baseline_half_width),
        "calibration_coverage": _round(baseline_coverage, 4),
    }

    model = {
        "id": "revenue_forecast",
        "name": "Dự báo doanh thu quý tới",
        "task": "one_quarter_ahead_revenue_growth",
        "target": "Tăng trưởng log doanh thu YoY tại quý t+1, cộng lại mức doanh thu cùng kỳ năm trước",
        "features": FORECAST_FEATURES,
        "rows": row_count,
        "companies": ["MSFT", "GOOGL"],
        "selected": {
            "name": best["name"],
            "algorithm": best["algorithm"],
            "alpha": best["alpha"],
        },
        "metrics": best["metrics"],
        "interval_coverage": _round(calibration_coverage, 4),
        "residual_quantile": _round(half_width),
        "baselines": baselines,
        "skill_vs_best_baseline": skill_vs_best,
        "skill_vs_seasonal_naive": skills["seasonal_naive"],
        "skill_vs_last_quarter_naive": skills["last_quarter_naive"],
        "skill_vs_mean_growth_naive": skills["mean_growth_naive"],
        "skill_vs_growth_persistence": skills["growth_persistence"],
        "verdict": verdict_code,
        "verdict_text": verdict_text,
        "protocol": {
            "scheme": "rolling-origin expanding window",
            "minimum_train_quarters": minimum_train,
            "test_quarters": len(splits),
            "gap_quarters": gap,
            "evaluation_points": int(mask.sum()),
            "target": "yoy_log_growth",
        },
        "folds": best["folds"],
        "coefficients": final_coefficients,
        "candidates": [
            {
                "name": item["name"],
                "algorithm": item["algorithm"],
                "alpha": item["alpha"],
                "metrics": item["metrics"],
                "growth_mae": item["growth_mae"],
            }
            for item in evaluated
        ],
        "limitations": [
            "Chỉ có 19 quý mỗi công ty; mô hình gộp hai công ty để có thêm quan sát.",
            "Kiểm định rolling-origin một bước, 6 quý cuối; không phải dự báo đa bước.",
            "Doanh thu quý 4 chưa công bố tại thời điểm chạy nên dự báo là ngoài mẫu thật.",
            "Chọn alpha và báo cáo trên cùng các fold; chưa có nested CV vì mẫu quá nhỏ.",
            "Mô hình không vượt baseline carry-forward YoY, nên điểm dự báo xuất bản dùng baseline; ML chỉ là challenger.",
        ],
    }
    return forecast, model


def evaluate_investment_growth(
    panel: pd.DataFrame, config: dict[str, Any], seed: int
) -> dict[str, Any]:
    """Does prior-quarter investment explain next-quarter growth better than persistence?"""
    data, matrix, target = growth_matrix(panel, GROWTH_FEATURES)
    data = data.reset_index(drop=True)
    minimum_train = int(config.get("min_train_quarters", 6))
    test_quarters = int(config.get("test_quarters", 7))
    gap = int(config.get("gap", 1))
    splits = _rolling_splits(data, minimum_train, test_quarters, gap)
    candidates = _linear_candidates(
        list(config.get("ridge_alphas", [0.1, 1.0, 3.0, 10.0])),
        list(config.get("lasso_alphas", [0.001, 0.005, 0.01])),
    )

    evaluated: list[dict[str, Any]] = []
    for candidate in candidates:
        out_of_fold, folds = _cross_validate(
            candidate["estimator"], matrix, target, splits
        )
        mask = ~np.isnan(out_of_fold)
        evaluated.append(
            {
                "name": candidate["name"],
                "algorithm": candidate["algorithm"],
                "alpha": candidate["alpha"],
                "metrics": _regression_metrics(target[mask], out_of_fold[mask]),
                "folds": folds,
                "_oof": out_of_fold,
            }
        )
        _attach_fold_quarters(folds, data, splits)

    best = _select(evaluated)
    mask = ~np.isnan(best["_oof"])
    current_growth = data.loc[mask, "revenue_growth_yoy"].to_numpy(dtype=float)
    actual_growth = target[mask]
    predicted_growth = best["_oof"][mask]
    baseline_metrics = {
        "n": int(actual_growth.size),
        "mae": _round(_mae(actual_growth, current_growth)),
        "rmse": _round(
            math.sqrt(float(np.mean((current_growth - actual_growth) ** 2)))
        ),
    }
    mean_growth_prediction = np.full(len(data), np.nan)
    for train, test in splits:
        mean_growth_prediction[test] = target[train].mean()
    mean_growth_metrics = {
        "n": int(actual_growth.size),
        "mae": _round(_mae(actual_growth, mean_growth_prediction[mask])),
        "rmse": _round(
            math.sqrt(
                float(
                    np.mean(
                        (mean_growth_prediction[mask] - actual_growth) ** 2
                    )
                )
            )
        ),
    }
    model_metrics = {
        "n": int(actual_growth.size),
        "mae": _round(_mae(actual_growth, predicted_growth)),
        "rmse": _round(
            math.sqrt(float(np.mean((predicted_growth - actual_growth) ** 2)))
        ),
        "mape_percent": _round(
            float(
                np.mean(
                    np.abs(predicted_growth - actual_growth)
                    / np.maximum(np.abs(actual_growth), 1e-6)
                )
            )
            * 100,
            3,
        ),
    }
    directional = float(
        np.mean(
            np.sign(predicted_growth - current_growth)
            == np.sign(actual_growth - current_growth)
        )
    )
    skill = (
        _round(1 - model_metrics["mae"] / baseline_metrics["mae"], 4)
        if baseline_metrics["mae"]
        else None
    )
    skill_mean = (
        _round(1 - model_metrics["mae"] / mean_growth_metrics["mae"], 4)
        if mean_growth_metrics["mae"]
        else None
    )
    verdict_code = (
        "beat_persistence"
        if skill is not None and skill > 0
        else "did_not_beat_persistence"
    )

    final_estimator = clone(
        next(c for c in candidates if c["name"] == best["name"])["estimator"]
    )
    final_estimator.fit(matrix, target)
    final_coefficients = _coefficients(
        final_estimator,
        GROWTH_FEATURES,
        intervals=_bootstrap_coefficient_intervals(
            final_estimator,
            matrix,
            target,
            data["ordinal"].to_numpy(dtype=int),
            GROWTH_FEATURES,
            seed + 17,
            iterations=int(config.get("bootstrap_iterations", 1000)),
        ),
        stability=_coefficient_stability(
            final_estimator, matrix, target, splits, GROWTH_FEATURES
        ),
    )

    return {
        "id": "investment_growth",
        "name": "Đầu tư quý trước → tăng trưởng quý sau",
        "task": "next_quarter_growth",
        "target": "Tăng trưởng doanh thu YoY tại quý t+1",
        "features": GROWTH_FEATURES,
        "rows": int(len(data)),
        "selected": {
            "name": best["name"],
            "algorithm": best["algorithm"],
            "alpha": best["alpha"],
        },
        "metrics": model_metrics,
        "baseline": baseline_metrics,
        "baseline_mean_growth": mean_growth_metrics,
        "skill_vs_persistence": skill,
        "skill_vs_mean_growth": skill_mean,
        "directional_accuracy": _round(directional, 4),
        "verdict": verdict_code,
        "verdict_text": (
            "Mô hình có giải thích tốt hơn persistence trên dữ liệu kiểm định."
            if verdict_code == "beat_persistence"
            else "Mô hình không vượt persistence; hệ số chỉ dùng để đọc hướng liên hệ, không để dự báo."
        ),
        "protocol": {
            "scheme": "rolling-origin expanding window",
            "minimum_train_quarters": minimum_train,
            "test_quarters": len(splits),
            "gap_quarters": gap,
            "evaluation_points": int(mask.sum()),
        },
        "folds": best["folds"],
        "coefficients": final_coefficients,
        "candidates": [
            {
                "name": item["name"],
                "algorithm": item["algorithm"],
                "alpha": item["alpha"],
                "metrics": item["metrics"],
            }
            for item in evaluated
        ],
        "limitations": [
            "n rất nhỏ sau khi trừ độ trễ YoY; hệ số không ổn định qua các fold.",
            "R&D và CapEx là proxy cấp công ty, không phải chi tiêu AI thuần.",
            "Không có kết luận nhân quả từ hệ số hồi quy.",
        ],
    }


def _window_hits(windows: np.ndarray, position: int, window: int) -> bool:
    size = len(windows)
    start = max(0, position - window)
    stop = min(size, position + window + 1)
    return bool(windows[start:stop].any())


def _window_hit_profile(windows: np.ndarray, window: int) -> float:
    return float(
        np.mean([_window_hits(windows, index, window) for index in range(len(windows))])
    )


def _event_overlap(
    windows: dict[str, np.ndarray],
    frames: dict[str, pd.DataFrame],
    events: list[dict[str, Any]],
    window: int,
    iterations: int,
    seed: int,
    flag_column: str,
    score_column: str,
) -> dict[str, Any]:
    """Measure whether event publications fall inside flagged windows."""
    matches: list[dict[str, Any]] = []
    for event in events:
        ticker = str(event.get("ticker"))
        daily = frames.get(ticker)
        if daily is None:
            continue
        dates = [str(value) for value in daily["date"].tolist()]
        published = str(event.get("published_date"))
        position = int(np.searchsorted(dates, published))
        position = max(0, min(position, len(dates) - 1))
        start = max(0, position - window)
        stop = min(len(dates), position + window + 1)
        window_rows = daily.iloc[start:stop]
        flagged_window = window_rows[window_rows[flag_column]]
        matched = not flagged_window.empty
        matched_date = (
            str(
                flagged_window.sort_values(score_column, ascending=False).iloc[0][
                    "date"
                ]
            )
            if matched
            else None
        )
        matches.append(
            {
                "id": event.get("id"),
                "ticker": ticker,
                "title": event.get("title"),
                "published_date": published,
                "category": event.get("category"),
                "matched": matched,
                "matched_date": matched_date,
                "window_trading_days": window,
            }
        )

    total_events = len(matches)
    observed_hits = sum(1 for match in matches if match["matched"])
    base_hit_rates = {
        ticker: _window_hit_profile(windows[ticker], window) for ticker in windows
    }
    expected_hits = sum(
        len([match for match in matches if match["ticker"] == ticker])
        * base_hit_rates.get(ticker, 0.0)
        for ticker in windows
    )
    lift = _round(observed_hits / expected_hits, 4) if expected_hits > 0 else None

    rng = np.random.default_rng(seed)
    null_counts = np.empty(iterations, dtype=int)
    events_per_ticker = {
        ticker: len([match for match in matches if match["ticker"] == ticker])
        for ticker in windows
    }
    for iteration in range(iterations):
        total = 0
        for ticker, count in events_per_ticker.items():
            if count == 0:
                continue
            size = len(windows[ticker])
            positions = rng.integers(0, size, count)
            total += int(
                sum(
                    _window_hits(windows[ticker], int(position), window)
                    for position in positions
                )
            )
        null_counts[iteration] = total
    p_value = _round(
        (1 + int(np.sum(null_counts >= observed_hits))) / (1 + iterations), 4
    )

    return {
        "events": total_events,
        "observed_hits": observed_hits,
        "hit_rate": _round(observed_hits / total_events, 4) if total_events else None,
        "expected_hits": _round(expected_hits, 4),
        "base_hit_rate": _round(
            float(np.mean(list(base_hit_rates.values()))), 4
        )
        if base_hit_rates
        else None,
        "lift": lift,
        "p_value": p_value,
        "permutation_iterations": iterations,
        "matches": matches,
    }


def _mcnemar_exact(if_hits: list[bool], naive_hits: list[bool]) -> float:
    b = sum(1 for first, second in zip(if_hits, naive_hits) if first and not second)
    c = sum(1 for first, second in zip(if_hits, naive_hits) if second and not first)
    if b + c == 0:
        return 1.0
    tail = min(b, c)
    total = b + c
    p_value = 2 * sum(comb(total, index) for index in range(tail + 1)) / (2**total)
    return float(min(1.0, p_value))


def detect_anomalies(
    prices_by_ticker: dict[str, list[dict[str, Any]]],
    events: list[dict[str, Any]],
    config: dict[str, Any],
    seed: int,
) -> dict[str, Any]:
    """Isolation Forest on daily features, plus a naive baseline and event test."""
    contamination = float(config.get("contamination", 0.05))
    estimators = int(config.get("n_estimators", 200))
    window = int(config.get("window_trading_days", 1))
    iterations = int(config.get("permutation_iterations", 10_000))

    companies: dict[str, Any] = {}
    frames: dict[str, pd.DataFrame] = {}
    windows: dict[str, np.ndarray] = {}
    naive_windows: dict[str, np.ndarray] = {}
    naive_thresholds: dict[str, float] = {}
    for ticker in sorted(prices_by_ticker):
        daily = build_daily_features(prices_by_ticker[ticker])
        if len(daily) < 60:
            companies[ticker] = {
                "available": False,
                "reason": f"only {len(daily)} usable trading days",
            }
            continue
        matrix = daily[ANOMALY_FEATURES].to_numpy(dtype=float)
        model = IsolationForest(
            n_estimators=estimators,
            contamination=contamination,
            random_state=seed,
            n_jobs=1,
        )
        model.fit(matrix)
        daily = daily.copy()
        daily["anomaly_score"] = -model.score_samples(matrix)
        daily["anomaly"] = model.predict(matrix) == -1
        daily["abs_return"] = daily["daily_return"].abs()
        threshold = float(np.quantile(daily["abs_return"], 1 - contamination))
        daily["naive_flag"] = daily["abs_return"] >= threshold
        frames[ticker] = daily
        windows[ticker] = daily["anomaly"].to_numpy(dtype=bool)
        naive_windows[ticker] = daily["naive_flag"].to_numpy(dtype=bool)
        naive_thresholds[ticker] = threshold

        flagged = daily[daily["anomaly"]].copy()
        top = flagged.sort_values("anomaly_score", ascending=False).head(10)
        companies[ticker] = {
            "available": True,
            "trading_days": int(len(daily)),
            "flagged_days": int(len(flagged)),
            "naive_flagged_days": int(daily["naive_flag"].sum()),
            "naive_threshold": _round(threshold, 6),
            "base_rate": _round(float(len(flagged) / len(daily)), 4),
            "score_threshold": _round(-float(model.offset_)),
            "window": f"{str(daily.iloc[0]['date'])} → {str(daily.iloc[-1]['date'])}",
            "flagged_dates": [
                {
                    "date": str(row.date),
                    "score": _round(float(row.anomaly_score), 6),
                    "daily_return": _round(float(row.daily_return), 6),
                }
                for row in flagged.sort_values("date").itertuples()
            ],
            "top_days": [
                {
                    "date": str(row.date),
                    "score": _round(float(row.anomaly_score), 6),
                    "daily_return": _round(float(row.daily_return), 6),
                    "intraday_range": _round(float(row.intraday_range), 6),
                    "volume_change": _round(float(row.volume_change), 6),
                    "close": _round(float(row.close), 4),
                }
                for row in top.itertuples()
            ],
        }

    verified_events = [
        event
        for event in events
        if isinstance(event, dict)
        and event.get("review_status") == "verified"
        and event.get("ticker") in frames
    ]
    if_overlap = _event_overlap(
        windows,
        frames,
        verified_events,
        window,
        iterations,
        seed,
        "anomaly",
        "anomaly_score",
    )
    naive_overlap = _event_overlap(
        naive_windows,
        frames,
        verified_events,
        window,
        iterations,
        seed,
        "naive_flag",
        "abs_return",
    )
    if_hits = [match["matched"] for match in if_overlap["matches"]]
    naive_hits = [match["matched"] for match in naive_overlap["matches"]]
    both = sum(1 for first, second in zip(if_hits, naive_hits) if first and second)
    if_only = sum(
        1 for first, second in zip(if_hits, naive_hits) if first and not second
    )
    naive_only = sum(
        1 for first, second in zip(if_hits, naive_hits) if second and not first
    )
    neither = len(if_hits) - both - if_only - naive_only
    mcnemar_p = _mcnemar_exact(if_hits, naive_hits)
    beats_naive = (
        if_overlap["observed_hits"] > naive_overlap["observed_hits"]
        and mcnemar_p < 0.05
    )
    comparison = {
        "both": both,
        "if_only": if_only,
        "naive_only": naive_only,
        "neither": neither,
        "mcnemar_p": _round(mcnemar_p, 4),
        "verdict": "beats_naive" if beats_naive else "not_better_than_naive",
        "verdict_text": (
            "Isolation Forest bắt được nhiều sự kiện hơn baseline biến động đơn giản "
            "với khác biệt có ý nghĩa."
            if beats_naive
            else "Isolation Forest không vượt baseline biến động đơn giản; giá trị "
            "của mô hình chỉ là xếp hạng mức bất thường, không phải phát hiện sự kiện."
        ),
    }
    verified_count = len(if_overlap["matches"])
    verdict = (
        "enriched"
        if verified_count and if_overlap["p_value"] <= 0.05
        else "no_enrichment"
    )
    if_overlap["verdict"] = verdict
    if_overlap["verdict_text"] = (
        "Ngày công bố AI rơi vào cửa sổ bất thường nhiều hơn ngẫu nhiên có ý nghĩa "
        "thống kê (mẫu nhỏ, tham khảo)."
        if verdict == "enriched"
        else "Chưa thấy bằng chứng rằng ngày công bố AI trùng ngày bất thường nhiều hơn ngẫu nhiên."
    )
    if_overlap["baseline"] = {
        "method": f"top {contamination * 100:.0f}% |daily return|",
        "observed_hits": naive_overlap["observed_hits"],
        "hit_rate": naive_overlap["hit_rate"],
        "expected_hits": naive_overlap["expected_hits"],
        "lift": naive_overlap["lift"],
        "p_value": naive_overlap["p_value"],
    }
    if_overlap["comparison"] = comparison
    if_overlap["baseline_matches"] = naive_overlap["matches"]

    return {
        "available": bool(frames),
        "method": {
            "algorithm": "IsolationForest",
            "features": ANOMALY_FEATURES,
            "contamination": contamination,
            "n_estimators": estimators,
            "seed": seed,
            "window_trading_days": window,
            "baseline": "top_abs_daily_return",
        },
        "companies": companies,
        "event_overlap": if_overlap,
        "limitations": [
            "Contamination cố định 5% là lựa chọn phân tích, không phải ngưỡng thị trường.",
            "Chỉ 18 sự kiện AI; kiểm định hoán vị có độ phân giải thô.",
            "Baseline |return| top 5% đạt cùng số sự kiện; không có bằng chứng IF vượt baseline.",
            "Trùng ngày không hàm ý quan hệ nhân quả hay khuyến nghị giao dịch.",
        ],
    }


def _bootstrap_cluster_stability(
    matrix: np.ndarray,
    labels: np.ndarray,
    k: int,
    seed: int,
    iterations: int = 200,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    scores: list[float] = []
    for _ in range(int(iterations)):
        index = rng.integers(0, len(matrix), len(matrix))
        sampled = KMeans(
            n_clusters=k,
            n_init=10,
            random_state=seed,
        ).fit_predict(matrix[index])
        scores.append(float(adjusted_rand_score(labels[index], sampled)))
    return {
        "bootstrap_ari": _round(float(np.mean(scores)), 4),
        "p05": _round(float(np.percentile(scores, 5)), 4),
        "iterations": int(iterations),
    }


def cluster_segments(
    financials: dict[str, Any],
    panel: pd.DataFrame,
    config: dict[str, Any],
    seed: int,
) -> dict[str, Any]:
    """K-means over segment-quarter growth and revenue share."""
    observations = build_segment_observations(financials)
    complete = observations.dropna(subset=["growth", "share", "log_value"]).copy()
    minimum = int(config.get("min_cluster_size", 5))
    candidates: list[dict[str, Any]] = []
    matrix = None

    if len(complete) >= max(8, minimum * 2):
        matrix = StandardScaler().fit_transform(
            complete[["growth", "share", "log_value"]].to_numpy(dtype=float)
        )
        k_min = max(2, int(config.get("k_min", 2)))
        k_max = min(int(config.get("k_max", 4)), len(complete) // minimum)
        for k in range(k_min, k_max + 1):
            model = KMeans(
                n_clusters=k,
                n_init=int(config.get("n_init", 20)),
                random_state=seed,
            )
            labels = model.fit_predict(matrix)
            sizes = np.bincount(labels).tolist()
            integrity = _segments_not_split(complete, labels)
            score = float(silhouette_score(matrix, labels))
            candidates.append(
                {
                    "k": k,
                    "silhouette": _round(score, 4),
                    "sizes": sizes,
                    "segment_integrity": integrity,
                    "eligible": bool(integrity and min(sizes) >= minimum),
                    "_labels": labels,
                }
            )
        eligible = [item for item in candidates if item["eligible"]]
        if eligible:
            selected = max(eligible, key=lambda item: (item["silhouette"], item["k"]))
        elif candidates:
            # Never publish a clustering that splits one reported segment across
            # clusters: prefer the smallest k that keeps segments intact.
            intact = [item for item in candidates if item["segment_integrity"]]
            selected = min(intact or candidates, key=lambda item: item["k"])
        else:
            selected = None
    else:
        selected = None

    if selected is None:
        return {
            "available": False,
            "reason": "Không đủ quan sát mảng- quý để phân cụm.",
            "observations": int(len(complete)),
            "clusters": [],
            "drivers": [],
            "assignments": [],
            "candidates": candidates,
        }

    labels = selected["_labels"]
    complete["cluster"] = labels
    profiles: list[dict[str, Any]] = []
    for cluster_id in sorted(set(int(value) for value in labels)):
        members = complete[complete["cluster"] == cluster_id]
        grouped = (
            members.groupby(["ticker", "segment_name"], sort=True)
            .agg(
                observations=("growth", "size"),
                mean_growth=("growth", "mean"),
                mean_share=("share", "mean"),
            )
            .reset_index()
        )
        profiles.append(
            {
                "id": cluster_id,
                "observations": int(len(members)),
                "mean_growth": _round(float(members["growth"].mean())),
                "mean_share": _round(float(members["share"].mean())),
                "mean_revenue_musd": _round(float(members["value_musd"].mean()), 3),
                "growth_volatility": _round(float(members["growth"].std(ddof=0))),
                "members": [
                    {
                        "ticker": str(row.ticker),
                        "segment_name": str(row.segment_name),
                        "observations": int(row.observations),
                        "mean_growth": _round(float(row.mean_growth)),
                        "mean_share": _round(float(row.mean_share)),
                    }
                    for row in grouped.itertuples()
                ],
            }
        )

    label_names = [
        "Trụ cột doanh thu",
        "Động cơ tăng trưởng",
        "Mảng thử nghiệm quy mô nhỏ",
        "Mảng mở rộng",
    ]
    ranked = sorted(profiles, key=lambda item: (-item["mean_share"], item["id"]))
    for rank, profile in enumerate(ranked):
        profile["label"] = (
            label_names[rank] if rank < len(label_names) else f"Cụm {profile['id']}"
        )
        profile["description"] = (
            f"Tăng trưởng trung bình {profile['mean_growth'] * 100:.1f}% YoY, "
            f"tỷ trọng doanh thu {profile['mean_share'] * 100:.1f}%."
        )

    totals = {
        (str(row.ticker), int(row.ordinal)): float(row.revenue_musd)
        for row in panel.itertuples()
    }
    drivers: list[dict[str, Any]] = []
    for (ticker, name, scheme), group in complete.groupby(
        ["ticker", "segment_name", "segment_scheme"], sort=True
    ):
        ordered = group.sort_values("ordinal")
        if len(ordered) < 2:
            continue
        first = ordered.iloc[0]
        last = ordered.iloc[-1]
        total_first = totals.get((ticker, int(first["ordinal"])))
        total_last = totals.get((ticker, int(last["ordinal"])))
        delta_total = (
            total_last - total_first
            if total_first is not None and total_last is not None
            else None
        )
        contribution = (
            (float(last["value_musd"]) - float(first["value_musd"])) / delta_total
            if delta_total and delta_total > 0
            else None
        )
        drivers.append(
            {
                "ticker": ticker,
                "segment_name": name,
                "segment_scheme": scheme,
                "latest_quarter": str(last["calendar_key"]),
                "latest_revenue_musd": _round(float(last["value_musd"]), 3),
                "latest_growth": _round(float(last["growth"])),
                "latest_share": _round(float(last["share"])),
                "share_change": _round(float(last["share"]) - float(first["share"])),
                "growth_contribution": _round(contribution)
                if contribution is not None
                else None,
                "cluster": int(last["cluster"]),
            }
        )
    drivers.sort(
        key=lambda item: (
            -(item["growth_contribution"] or -1),
            item["ticker"],
            item["segment_name"],
        )
    )

    assignments = [
        {
            "ticker": str(row.ticker),
            "segment_name": str(row.segment_name),
            "segment_scheme": str(row.segment_scheme),
            "calendar_key": str(row.calendar_key),
            "growth": _round(float(row.growth)),
            "share": _round(float(row.share)),
            "value_musd": _round(float(row.value_musd), 3),
            "cluster": int(row.cluster),
        }
        for row in complete.itertuples()
    ]

    stability = _bootstrap_cluster_stability(
        matrix if matrix is not None else np.zeros((len(complete), 3)),
        np.asarray(labels),
        int(selected["k"]),
        seed,
        iterations=int(config.get("stability_iterations", 200)),
    )

    return {
        "available": True,
        "observations": int(len(complete)),
        "k": int(selected["k"]),
        "silhouette": selected["silhouette"],
        "segment_integrity": selected["segment_integrity"],
        "stability": stability,
        "candidates": [
            {
                "k": item["k"],
                "silhouette": item["silhouette"],
                "sizes": item["sizes"],
                "segment_integrity": item["segment_integrity"],
                "eligible": item["eligible"],
            }
            for item in candidates
        ],
        "features": ["growth", "share", "log_value"],
        "scaler": "StandardScaler",
        "selection_rule": (
            "k chọn theo silhouette lớn nhất trong 2..4, yêu cầu mỗi cụm có ít nhất "
            f"{minimum} quan sát và không tách một mảng sang nhiều cụm. "
            "Độ ổn định bootstrap được báo cáo nhưng không dùng để chọn k."
        ),
        "clusters": ranked,
        "drivers": drivers,
        "assignments": assignments,
        "limitations": [
            "Mỗi mảng chỉ có 9 quan sát quý có tăng trưởng YoY; cụm là mô tả, không phải dự báo.",
            "MSFT đổi cấu trúc mảng năm 2026; chỉ mảng comparable=true được dùng.",
            "Nhãn cụm do thuật toán gán theo tỷ trọng/tăng trưởng, không phải phân loại của công ty.",
            "Bootstrap ARI có thể thấp ở đuôi phân phối vì mẫu mảng-quý nhỏ.",
        ],
    }


def _segments_not_split(observations: pd.DataFrame, labels: np.ndarray) -> bool:
    frame = observations.assign(cluster=labels)
    for _, group in frame.groupby(
        ["ticker", "segment_name", "segment_scheme"], sort=True
    ):
        if group["cluster"].nunique() > 1:
            return False
    return True
