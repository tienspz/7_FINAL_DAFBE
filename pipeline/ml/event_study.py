"""Event study around verified AI announcements (market-model abnormal returns).

Method (kept deliberately simple and auditable):

* event day ``t=0`` is the first trading session on or after ``published_date``;
* the market model ``R_i,t = alpha + beta * R_SPY,t + epsilon`` is estimated by
  OLS over ``[-120, -21]`` trading sessions, i.e. it ends 21 sessions before the
  event, so event-window returns never enter the estimation;
* abnormal returns are ``AR_i,t = R_i,t - (alpha + beta * R_SPY,t)`` and the
  reported CARs are summed over ``[-1,+1]``, ``[-5,+5]`` and ``[0,+20]``.

A placebo check draws random pseudo-event dates with the same tickers and the
same number of events per ticker, excluding sessions near the real events, and
repeats the identical CAR calculation. The share of draws whose mean CAR is at
least the observed mean gives a one-sided p-value (Holm-adjusted across the
three windows): it says how ordinary the observed reaction is for these stocks,
not whether AI caused it.

Because CAR windows of nearby announcements overlap, a greedy subset keeps only
events separated by more than the widest window, and the same CAR/placebo
calculation is repeated on that subset so the dependence is visible instead of
assumed away.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

DEFAULT_CONFIG: dict[str, Any] = {
    "estimation_start": -120,
    "estimation_end": -21,
    "min_estimation_observations": 60,
    "windows": {"-1,+1": (-1, 1), "-5,+5": (-5, 5), "0,+20": (0, 20)},
    "placebo_iterations": 1000,
    "placebo_seed": 20261108,
    "placebo_exclusion_sessions": 20,
    "placebo_histogram_bins": 21,
    "bootstrap_iterations": 2000,
    "bootstrap_seed": None,
}


def _round(value: float, digits: int = 6) -> float:
    return float(round(float(value), digits))


def _settings(config: dict[str, Any] | None) -> dict[str, Any]:
    settings = dict(DEFAULT_CONFIG)
    for key, value in (config or {}).items():
        if key == "windows" and isinstance(value, dict):
            settings["windows"] = {
                str(label): (int(bounds[0]), int(bounds[1]))
                for label, bounds in value.items()
            }
        else:
            settings[key] = value
    return settings


def _base_payload(
    settings: dict[str, Any], benchmark: str, event_shift: int = 0
) -> dict[str, Any]:
    """Fields every result shares, so the empty and full payloads cannot drift."""
    windows = settings["windows"]
    bootstrap_seed = settings.get("bootstrap_seed")
    if bootstrap_seed is None:
        bootstrap_seed = int(settings["placebo_seed"]) + 1
    event_date_rule = (
        "first_trading_session_on_or_after_published_date"
        if event_shift == 0
        else (
            "trading_session_after_first_session_on_or_after_published_date"
            if event_shift == 1
            else f"trading_session_plus_{event_shift}_after_published_date"
        )
    )
    return {
        "benchmark": benchmark,
        # Only the descriptive strings live here; the estimation bounds, minimum
        # observations and windows are already reported top-level below.
        "method": {
            "model": "market_model_ols",
            "return_definition": "simple_daily_return_on_adjusted_close",
            "event_date_rule": event_date_rule,
        },
        "inference": {
            "ci95_method": "bootstrap_percentile",
            "ci95_iterations": int(settings.get("bootstrap_iterations", 2000)),
            "ci95_seed": int(bootstrap_seed),
        },
        "estimation_window": {
            "start": int(settings["estimation_start"]),
            "end": int(settings["estimation_end"]),
            "min_observations": int(settings["min_estimation_observations"]),
        },
        "windows": list(windows),
    }


def _empty_placebo(settings: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        "available": False,
        "reason": reason,
        "method": "random_event_dates_same_ticker_same_count",
        "iterations": int(settings["placebo_iterations"]),
        "seed": int(settings["placebo_seed"]),
        "exclusion_sessions": int(settings["placebo_exclusion_sessions"]),
        "events_per_draw": 0,
        "eligible_sessions": {},
        "windows": {},
    }


def _empty_independence(reason: str) -> dict[str, Any]:
    return {
        "available": False,
        "reason": reason,
        "event_count": 0,
        "dropped_events": [],
        "summary": {},
    }


def _empty_payload(base: dict[str, Any], settings: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        **base,
        "available": False,
        "reason": reason,
        "usable": False,
        "event_count": 0,
        "usable_event_count": 0,
        "events": [],
        "summary": {label: _summary([], settings) for label in base["windows"]},
        "placebo": _empty_placebo(settings, reason),
        "independence": _empty_independence(reason),
        "sensitivity": {
            "available": False,
            "reason": reason,
            "rule": "shift_event_one_trading_session_forward",
        },
        "benchmark_sensitivity": {"available": False, "reason": reason},
        "categories": [],
        "limitations": [reason],
    }


def _daily_returns(rows: list[dict[str, Any]] | None) -> pd.DataFrame:
    """Return a date-indexed frame of simple daily returns from ``adj_close``."""
    if not rows:
        return pd.DataFrame(columns=["date", "daily_return"])
    frame = pd.DataFrame(rows)
    if not {"date", "adj_close"} <= set(frame.columns):
        return pd.DataFrame(columns=["date", "daily_return"])
    frame = frame.copy()
    frame["date"] = frame["date"].astype(str)
    frame["adj_close"] = pd.to_numeric(frame["adj_close"], errors="coerce")
    frame = frame[frame["adj_close"] > 0].sort_values("date")
    frame["daily_return"] = frame["adj_close"].pct_change()
    frame = frame.dropna(subset=["daily_return"])
    return frame[["date", "daily_return"]].reset_index(drop=True)


def _aligned_series(
    ticker_returns: pd.DataFrame, benchmark_returns: pd.DataFrame
) -> dict[str, Any]:
    """Align a stock and the benchmark on shared sessions."""
    merged = ticker_returns.merge(
        benchmark_returns,
        on="date",
        how="inner",
        suffixes=("", "_benchmark"),
    ).sort_values("date").reset_index(drop=True)
    return {
        "dates": merged["date"].tolist(),
        "stock": merged["daily_return"].to_numpy(dtype=float),
        "market": merged["daily_return_benchmark"].to_numpy(dtype=float),
    }


def _bootstrap_mean_ci(
    values: np.ndarray, settings: dict[str, Any]
) -> dict[str, float | None]:
    """Percentile bootstrap CI for the mean; deterministic and cheap for n<=20."""
    if values.size < 2:
        return {"ci95_low": None, "ci95_high": None}
    iterations = int(settings.get("bootstrap_iterations", 2000))
    if iterations <= 0:
        return {"ci95_low": None, "ci95_high": None}
    seed = settings.get("bootstrap_seed")
    if seed is None:
        seed = int(settings["placebo_seed"]) + 1
    rng = np.random.default_rng(int(seed))
    samples = rng.integers(0, values.size, size=(iterations, values.size))
    means = values[samples].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return {"ci95_low": _round(float(low)), "ci95_high": _round(float(high))}


def _summary(
    values: list[float], settings: dict[str, Any] | None = None
) -> dict[str, Any]:
    finite = [value for value in values if value is not None and np.isfinite(value)]
    if not finite:
        return {
            "n": 0,
            "mean": None,
            "median": None,
            "positive_share": None,
            "ci95_low": None,
            "ci95_high": None,
        }
    array = np.asarray(finite, dtype=float)
    result: dict[str, Any] = {
        "n": int(array.size),
        "mean": _round(float(array.mean())),
        "median": _round(float(np.median(array))),
        "positive_share": _round(float(np.mean(array > 0)), 4),
    }
    result.update(_bootstrap_mean_ci(array, settings or DEFAULT_CONFIG))
    return result


def _car_summary(
    rows: list[dict[str, Any]], label: str, settings: dict[str, Any] | None = None
) -> dict[str, Any]:
    return _summary(
        [row["car"][label] for row in rows if row["car"].get(label) is not None],
        settings,
    )


def _histogram(values: np.ndarray, bins: int) -> dict[str, Any] | None:
    if values.size == 0 or bins <= 0:
        return None
    counts, edges = np.histogram(values, bins=bins)
    return {
        "bin_edges": [_round(float(edge), 6) for edge in edges],
        "counts": [int(count) for count in counts],
    }


def _holm(p_values: dict[str, float | None]) -> dict[str, float]:
    """Holm step-down adjustment across the CAR windows tested together."""
    ordered = sorted((p_value, label) for label, p_value in p_values.items() if p_value is not None)
    total = len(ordered)
    adjusted: dict[str, float] = {}
    running = 0.0
    for index, (p_value, label) in enumerate(ordered):
        running = max(running, (total - index) * p_value)
        adjusted[label] = _round(min(1.0, running), 4)
    return adjusted


def _placebo_window(
    values: np.ndarray, observed_mean: float | None, bins: int
) -> dict[str, Any]:
    """One-sided p-value and null histogram of the observed mean against placebo."""
    stats: dict[str, Any] = {
        "observed": observed_mean,
        "null_mean": None,
        "null_std": None,
        "null_p05": None,
        "null_p95": None,
        "p_value": None,
        "p_value_holm": None,
        "null_histogram": None,
        "draws": int(values.size),
    }
    if values.size == 0 or observed_mean is None:
        return stats
    stats.update(
        {
            "null_mean": _round(float(values.mean())),
            "null_std": _round(float(values.std(ddof=1))) if values.size > 1 else 0.0,
            "null_p05": _round(float(np.percentile(values, 5))),
            "null_p95": _round(float(np.percentile(values, 95))),
            "p_value": _round(
                (1 + int(np.sum(values >= observed_mean))) / (1 + values.size), 4
            ),
            "null_histogram": _histogram(values, bins),
        }
    )
    return stats


def _estimation_bounds(position: int, settings: dict[str, Any]) -> tuple[int, int]:
    start = max(0, position + int(settings["estimation_start"]))
    end = position + int(settings["estimation_end"])  # inclusive
    return start, end


def _market_model_car(
    series: dict[str, Any],
    position: int,
    windows: dict[str, tuple[int, int]],
    settings: dict[str, Any],
) -> dict[str, Any]:
    """Fit the market model at ``position`` and sum abnormal returns per window.

    The estimation slice ends at ``position - 21`` so no event-window return can
    influence alpha/beta. Returns a status instead of raising, so the same
    routine also serves placebo draws whose window may be too short.
    """
    stock = series["stock"]
    market = series["market"]
    start, end = _estimation_bounds(position, settings)
    if end < start:
        return {
            "status": "insufficient_window",
            "estimation_obs": 0,
            "reason": "Không có phiên nào trước cửa sổ sự kiện.",
        }
    valid = np.isfinite(stock[start : end + 1]) & np.isfinite(market[start : end + 1])
    observations = int(valid.sum())
    if observations < int(settings["min_estimation_observations"]):
        return {
            "status": "insufficient_window",
            "estimation_obs": observations,
            "reason": (
                f"Chỉ có {observations} phiên ước lượng "
                f"(cần {settings['min_estimation_observations']})."
            ),
        }

    design = np.column_stack([np.ones(observations, dtype=float), market[start : end + 1][valid]])
    coefficients, _, rank, _ = np.linalg.lstsq(design, stock[start : end + 1][valid], rcond=None)
    if rank < 2:
        return {
            "status": "insufficient_window",
            "estimation_obs": observations,
            "reason": "Ma trận ước lượng suy biến.",
        }

    alpha, beta = float(coefficients[0]), float(coefficients[1])
    cars: dict[str, float | None] = {}
    truncated: list[str] = []
    for label, (offset_start, offset_end) in windows.items():
        lower = max(0, position + offset_start)
        upper = min(len(stock), position + offset_end + 1)
        # Abnormal returns only over the window: placebo runs this once per draw.
        window_abnormal = stock[lower:upper] - (alpha + beta * market[lower:upper])
        values = window_abnormal[np.isfinite(window_abnormal)]
        if values.size < offset_end - offset_start + 1:
            truncated.append(label)
        cars[label] = _round(float(values.sum())) if values.size else None

    return {
        "status": "ok",
        "estimation_obs": observations,
        "alpha": _round(alpha),
        "beta": _round(beta),
        "car": cars,
        "truncated": truncated,
    }


def _empty_event(
    event: dict[str, Any], windows: dict[str, tuple[int, int]]
) -> dict[str, Any]:
    return {
        "id": event.get("id"),
        "ticker": str(event.get("ticker")),
        "title": event.get("title"),
        "category": event.get("category"),
        "published_date": str(event.get("published_date", "")),
        "event_date": None,
        "estimation_obs": 0,
        "alpha": None,
        "beta": None,
        "car": {label: None for label in windows},
        "status": "missing_price",
    }


def _placebo(
    series_by_ticker: dict[str, dict[str, Any]],
    event_positions: dict[str, list[int]],
    event_counts: dict[str, int],
    windows: dict[str, tuple[int, int]],
    settings: dict[str, Any],
    observed: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Random pseudo-events with the same tickers and counts as the real events."""
    iterations = int(settings["placebo_iterations"])
    seed = int(settings["placebo_seed"])
    exclusion = int(settings["placebo_exclusion_sessions"])
    label_list = list(windows)
    events_per_draw = int(sum(event_counts.values()))
    if iterations <= 0 or events_per_draw == 0:
        return _empty_placebo(settings, "Không đủ sự kiện để chạy placebo.")

    min_offset = min(bounds[0] for bounds in windows.values())
    max_offset = max(bounds[1] for bounds in windows.values())
    minimum_observations = int(settings["min_estimation_observations"])
    eligible: dict[str, np.ndarray] = {}
    for ticker, series in series_by_ticker.items():
        size = len(series["stock"])
        blocked = np.zeros(size, dtype=bool)
        for position in event_positions.get(ticker, []):
            blocked[max(0, position - exclusion) : min(size, position + exclusion + 1)] = True
        candidates: list[int] = []
        for position in range(size):
            if blocked[position] or position + min_offset < 0 or position + max_offset >= size:
                continue
            start, end = _estimation_bounds(position, settings)
            if end - start + 1 >= minimum_observations:
                candidates.append(position)
        eligible[ticker] = np.asarray(candidates, dtype=int)

    wanted = {ticker: count for ticker, count in event_counts.items() if count > 0}
    if not wanted or any(len(eligible[ticker]) == 0 for ticker in wanted):
        return _empty_placebo(settings, "Không đủ phiên hợp lệ để rút ngày placebo.")

    rng = np.random.default_rng(seed)
    null_means: dict[str, list[float]] = {label: [] for label in label_list}
    for _ in range(iterations):
        drawn: dict[str, list[float]] = {label: [] for label in label_list}
        for ticker, count in wanted.items():
            pool = eligible[ticker]
            picks = rng.choice(pool, size=count, replace=len(pool) < count)
            for position in picks:
                fit = _market_model_car(
                    series_by_ticker[ticker], int(position), windows, settings
                )
                if fit["status"] != "ok":
                    continue
                for label in label_list:
                    if fit["car"][label] is not None:
                        drawn[label].append(fit["car"][label])
        for label in label_list:
            if drawn[label]:
                null_means[label].append(float(np.mean(drawn[label])))

    bins = int(settings["placebo_histogram_bins"])
    results = {
        label: _placebo_window(
            np.asarray(null_means[label], dtype=float), observed[label]["mean"], bins
        )
        for label in label_list
    }
    adjusted = _holm({label: stats["p_value"] for label, stats in results.items()})
    for label, stats in results.items():
        stats["p_value_holm"] = adjusted.get(label)

    return {
        "available": True,
        "method": "random_event_dates_same_ticker_same_count",
        "iterations": iterations,
        "seed": seed,
        "exclusion_sessions": exclusion,
        "events_per_draw": events_per_draw,
        "eligible_sessions": {ticker: int(len(pool)) for ticker, pool in eligible.items()},
        "windows": results,
    }


def _independence(
    usable: list[dict[str, Any]],
    positions: list[int],
    series_by_ticker: dict[str, dict[str, Any]],
    event_positions: dict[str, list[int]],
    windows: dict[str, tuple[int, int]],
    settings: dict[str, Any],
) -> dict[str, Any]:
    """Greedy subset whose CAR windows do not overlap across any two events."""
    separation = max(end - start for start, end in windows.values())
    order = sorted(
        range(len(usable)),
        key=lambda index: (usable[index]["event_date"], str(usable[index]["ticker"])),
    )
    kept: list[int] = []
    dropped: list[dict[str, Any]] = []
    for index in order:
        neighbor = next(
            (other for other in kept if abs(positions[index] - positions[other]) <= separation),
            None,
        )
        if neighbor is None:
            kept.append(index)
            continue
        dropped.append(
            {
                "id": usable[index]["id"],
                "ticker": usable[index]["ticker"],
                "event_date": usable[index]["event_date"],
                "reason": (
                    f"Cách {usable[neighbor]['event_date']} "
                    f"{abs(positions[index] - positions[neighbor])} phiên."
                ),
            }
        )

    subset = [usable[index] for index in sorted(kept, key=lambda i: usable[i]["event_date"])]
    counts: dict[str, int] = {}
    for row in subset:
        counts[row["ticker"]] = counts.get(row["ticker"], 0) + 1
    summary = {label: _car_summary(subset, label, settings) for label in windows}
    return {
        "available": bool(subset),
        "separation_sessions": separation,
        "rule": "greedy_keep_earliest_pairwise_gap_above_separation",
        "event_count": len(subset),
        "dropped_events": dropped,
        "summary": summary,
        "placebo": (
            _placebo(series_by_ticker, event_positions, counts, windows, settings, summary)
            if subset
            else _empty_placebo(settings, "Không có sự kiện độc lập.")
        ),
    }


def _compact_study(study: dict[str, Any]) -> dict[str, Any]:
    """Keep only the fields needed to compare conventions/benchmarks."""
    placebo = study.get("placebo", {})
    independence = study.get("independence", {})
    return {
        "available": bool(study.get("available")),
        "reason": study.get("reason"),
        "benchmark": study.get("benchmark"),
        "event_date_rule": study.get("method", {}).get("event_date_rule"),
        "event_count": study.get("event_count", 0),
        "usable_event_count": study.get("usable_event_count", 0),
        "summary": study.get("summary", {}),
        "placebo": {
            "available": bool(placebo.get("available")),
            "iterations": placebo.get("iterations"),
            "events_per_draw": placebo.get("events_per_draw"),
            "windows": {
                label: {
                    key: stats.get(key)
                    for key in (
                        "observed",
                        "p_value",
                        "p_value_holm",
                        "null_mean",
                        "null_p05",
                        "null_p95",
                    )
                }
                for label, stats in placebo.get("windows", {}).items()
            },
        },
        "independence": {
            "available": bool(independence.get("available")),
            "event_count": independence.get("event_count", 0),
            "summary": independence.get("summary", {}),
            "placebo": {
                label: {
                    key: stats.get(key)
                    for key in ("p_value", "p_value_holm")
                }
                for label, stats in independence.get("placebo", {})
                .get("windows", {})
                .items()
            },
        },
    }


def _sensitivity_block(
    primary: dict[str, Any], shifted: dict[str, Any]
) -> dict[str, Any]:
    """Compare the same-day convention with one extra trading session."""
    near = "-1,+1"
    primary_stats = primary.get("summary", {}).get(near, {})
    shifted_stats = shifted.get("summary", {}).get(near, {})
    mean_primary = primary_stats.get("mean")
    mean_shifted = shifted_stats.get("mean")
    p_primary = (
        primary.get("placebo", {}).get("windows", {}).get(near, {}).get("p_value")
    )
    p_shifted = (
        shifted.get("placebo", {}).get("windows", {}).get(near, {}).get("p_value")
    )
    if (
        not shifted.get("available")
        or shifted.get("usable_event_count", 0) == 0
        or mean_shifted is None
    ):
        return {
            "available": False,
            "reason": "Không đủ sự kiện để chạy sensitivity next-session.",
            "rule": "shift_event_one_trading_session_forward",
        }

    delta = (
        _round(float(mean_shifted) - float(mean_primary))
        if mean_primary is not None
        else None
    )
    sign_flip = (
        None
        if mean_primary is None
        else bool(float(mean_primary) * float(mean_shifted) < 0)
    )
    p_crosses = (
        None
        if p_primary is None or p_shifted is None
        else bool((float(p_primary) < 0.05) != (float(p_shifted) < 0.05))
    )
    sensitive = bool(sign_flip or p_crosses)
    return {
        "available": True,
        "rule": "shift_event_one_trading_session_forward",
        "reason": (
            "Kiểm tra độ nhạy khi tin được công bố sau giờ đóng cửa: "
            "phản ứng thực tế rơi vào phiên giao dịch kế tiếp."
        ),
        "study": _compact_study(shifted),
        "comparison": {
            "near_window": near,
            "mean_same_day": mean_primary,
            "mean_next_session": mean_shifted,
            "mean_delta": delta,
            "p_same_day": p_primary,
            "p_next_session": p_shifted,
            "sign_flip": sign_flip,
            "p_crosses_0_05": p_crosses,
            "verdict": "sensitive" if sensitive else "stable",
            "verdict_text": (
                "Kết quả đổi dấu hoặc mất ý nghĩa khi dời ngày sự kiện một phiên; "
                "không nên đọc kết quả same-day như một phát hiện độc lập."
                if sensitive
                else "Kết quả giữ nguyên hướng và mức ý nghĩa khi dời ngày sự kiện một phiên."
            ),
        },
    }


def _benchmark_sensitivity_block(
    primary: dict[str, Any], alternative: dict[str, Any], benchmark: str
) -> dict[str, Any]:
    """Compare the primary market model with a second broad-market benchmark."""
    near = "-1,+1"
    if not alternative.get("available") or alternative.get("usable_event_count", 0) == 0:
        return {
            "available": False,
            "benchmark": benchmark,
            "reason": f"Không đủ dữ liệu để chạy event study với benchmark {benchmark}.",
        }
    primary_mean = primary.get("summary", {}).get(near, {}).get("mean")
    alternative_mean = alternative.get("summary", {}).get(near, {}).get("mean")
    primary_p = (
        primary.get("placebo", {}).get("windows", {}).get(near, {}).get("p_value")
    )
    alternative_p = (
        alternative.get("placebo", {}).get("windows", {}).get(near, {}).get("p_value")
    )
    same_sign = (
        None
        if primary_mean is None or alternative_mean is None
        else bool(float(primary_mean) * float(alternative_mean) > 0)
    )
    return {
        "available": True,
        "benchmark": benchmark,
        "reason": "Kiểm tra độ nhạy của market model khi đổi benchmark.",
        "study": _compact_study(alternative),
        "comparison": {
            "near_window": near,
            "mean_primary": primary_mean,
            "mean_alternative": alternative_mean,
            "mean_delta": (
                _round(float(alternative_mean) - float(primary_mean))
                if primary_mean is not None and alternative_mean is not None
                else None
            ),
            "p_primary": primary_p,
            "p_alternative": alternative_p,
            "same_sign": same_sign,
        },
    }


def _category_summary(
    rows: list[dict[str, Any]], settings: dict[str, Any]
) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        if row.get("status") != "ok":
            continue
        category = str(row.get("category") or "unknown")
        groups.setdefault(category, []).append(row)
    return [
        {
            "category": category,
            "event_count": len(group),
            "summary": {
                label: _car_summary(group, label, settings)
                for label in settings["windows"]
            },
        }
        for category, group in sorted(groups.items())
    ]


def _build_event_study(
    prices_by_ticker: dict[str, list[dict[str, Any]]],
    events: list[dict[str, Any]],
    benchmark: str,
    settings: dict[str, Any],
    event_shift: int = 0,
) -> dict[str, Any]:
    """Core CAR calculation for one event-date convention."""
    windows: dict[str, tuple[int, int]] = settings["windows"]
    base = _base_payload(settings, benchmark, event_shift)

    benchmark_returns = _daily_returns(prices_by_ticker.get(benchmark))
    if benchmark_returns.empty:
        return _empty_payload(
            base, settings, f"Không có dữ liệu giá {benchmark} để tính market model."
        )

    verified = [
        event
        for event in events
        if isinstance(event, dict) and event.get("review_status") == "verified"
    ]
    if not verified:
        return _empty_payload(base, settings, "Không có sự kiện AI nào đã kiểm chứng.")

    series_by_ticker: dict[str, dict[str, Any]] = {}
    rows: list[dict[str, Any]] = []
    row_positions: list[int] = []
    event_positions: dict[str, list[int]] = {}
    for event in sorted(verified, key=lambda item: str(item.get("published_date", ""))):
        ticker = str(event.get("ticker"))
        row = _empty_event(event, windows)

        if ticker not in series_by_ticker:
            series_by_ticker[ticker] = _aligned_series(
                _daily_returns(prices_by_ticker.get(ticker)), benchmark_returns
            )
        series = series_by_ticker[ticker]
        if not series["dates"]:
            row["reason"] = f"Không có dữ liệu giá {ticker}."
            rows.append(row)
            row_positions.append(-1)
            continue

        position = (
            int(np.searchsorted(series["dates"], row["published_date"], side="left"))
            + event_shift
        )
        if position >= len(series["dates"]):
            row["reason"] = (
                "Sự kiện không còn phiên giao dịch kế tiếp trong snapshot."
                if event_shift
                else "Sự kiện sau phiên giao dịch cuối cùng của snapshot."
            )
            rows.append(row)
            row_positions.append(-1)
            continue

        row["event_date"] = series["dates"][position]
        event_positions.setdefault(ticker, []).append(position)
        fit = _market_model_car(series, position, windows, settings)
        row["estimation_obs"] = fit["estimation_obs"]
        if fit["status"] != "ok":
            row["status"] = fit["status"]
            row["reason"] = fit["reason"]
            rows.append(row)
            row_positions.append(-1)
            continue

        row.update(
            {
                "alpha": fit["alpha"],
                "beta": fit["beta"],
                "car": fit["car"],
            }
        )
        if fit["truncated"]:
            row["truncated_windows"] = fit["truncated"]
        if row["car"]["-1,+1"] is None:
            row["status"] = "missing_price"
            row["reason"] = "Thiếu phiên trong cửa sổ [-1,+1]."
        else:
            row["status"] = "ok"
        rows.append(row)
        row_positions.append(position)

    usable_pairs = [
        (row, row_positions[index])
        for index, row in enumerate(rows)
        if row["status"] == "ok"
    ]
    usable = [row for row, _ in usable_pairs]
    usable_positions = [position for _, position in usable_pairs]
    summary = {label: _car_summary(usable, label, settings) for label in windows}
    event_counts: dict[str, int] = {}
    for row in usable:
        event_counts[row["ticker"]] = event_counts.get(row["ticker"], 0) + 1

    return {
        **base,
        "available": bool(rows),
        "usable": bool(usable),
        "event_count": len(rows),
        "usable_event_count": len(usable),
        "events": rows,
        "summary": summary,
        "placebo": _placebo(
            series_by_ticker, event_positions, event_counts, windows, settings, summary
        ),
        "independence": _independence(
            usable, usable_positions, series_by_ticker, event_positions, windows, settings
        ),
        "limitations": [
            "Chỉ tương quan quanh sự kiện; không phải nhân quả hay khuyến nghị đầu tư.",
            f"n={len(usable)} sự kiện dùng được, cửa sổ CAR chồng lấn nên các quan sát không độc lập; "
            "tập không chồng lấn chỉ còn một phần và được báo cáo riêng.",
            f"Market model một nhân tố ({benchmark}) bỏ qua beta biến thiên và tin tức ngành.",
            "Cửa sổ [0,+20] dài, dễ hấp thụ các sự kiện khác; đây là phân tích exploratory.",
            "Placebo chỉ so sánh với phân bố CAR của chính hai mã này, không phải kiểm định nhân quả.",
            "p đã hiệu chỉnh Holm cho 3 cửa sổ, nhưng vẫn chưa hiệu chỉnh cho các phân tích khác trong dự án.",
            "Ngày sự kiện là phiên đầu tiên sau published_date; nếu tin công bố sau giờ đóng cửa, "
            "phản ứng thực tế ở phiên kế tiếp. Xem sensitivity.next_session.",
            "Khoảng tin cậy 95% bootstrap cho CAR trung bình; nếu khoảng chứa 0 thì chưa đủ "
            "bằng chứng về phản ứng dương.",
            "Category aggregate có n rất nhỏ (1-10 sự kiện/nhóm); chỉ để mô tả, không kiểm định.",
        ],
    }


def build_event_study(
    prices_by_ticker: dict[str, list[dict[str, Any]]],
    events: list[dict[str, Any]],
    benchmark: str = "SPY",
    config: dict[str, Any] | None = None,
    sensitivity_benchmarks: tuple[str, ...] = ("QQQ", "SPY"),
) -> dict[str, Any]:
    """Compute event-level and aggregate CARs for verified AI announcements.

    The primary result uses the first trading session on or after the published
    date. Two additive robustness blocks are attached:

    * ``sensitivity`` repeats the whole calculation with the event moved one
      trading session forward, which approximates after-close announcements;
    * ``benchmark_sensitivity`` repeats it with the first available alternative
      broad-market ETF (QQQ by default).
    """
    settings = _settings(config)
    primary = _build_event_study(
        prices_by_ticker, events, benchmark, settings, event_shift=0
    )
    shifted = _build_event_study(
        prices_by_ticker, events, benchmark, settings, event_shift=1
    )
    primary["sensitivity"] = _sensitivity_block(primary, shifted)

    alternatives = [
        candidate
        for candidate in sensitivity_benchmarks
        if candidate != benchmark and prices_by_ticker.get(candidate)
    ]
    if alternatives:
        alternative_benchmark = alternatives[0]
        alternative = _build_event_study(
            prices_by_ticker,
            events,
            alternative_benchmark,
            settings,
            event_shift=0,
        )
        primary["benchmark_sensitivity"] = _benchmark_sensitivity_block(
            primary, alternative, alternative_benchmark
        )
    else:
        primary["benchmark_sensitivity"] = {
            "available": False,
            "reason": "Không có dữ liệu benchmark thay thế trong snapshot.",
        }

    primary["categories"] = _category_summary(primary.get("events", []), settings)
    return primary
