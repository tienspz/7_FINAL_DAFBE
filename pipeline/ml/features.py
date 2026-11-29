"""Feature engineering for the AICOR ML layer.

Every input is part of the published dashboard contract (``financials.json``,
``ai_analysis.json`` and ``prices/<ticker>.json``). Functions are pure: they
take plain mappings/lists and return pandas objects, so the whole ML layer can
be replayed from a snapshot without network access.

Time safety: quarterly features are looked up by calendar ordinal (not by row
position), so a missing quarter can never silently pull a value from the wrong
year. Only information available at the forecast origin is used.
"""

from __future__ import annotations

import math
import re
from typing import Any

import numpy as np
import pandas as pd

_QUARTER_PATTERN = re.compile(r"^(\d{4})-Q([1-4])$")

# Predictors available at the quarter t that are used to forecast t+1.
FORECAST_FEATURES = [
    "lag1",
    "lag2",
    "sin_next",
    "cos_next",
    "rd_intensity",
    "capex_intensity",
    "operating_margin",
    "fcf_margin",
    "stock_return_quarter",
    "ticker_googl",
]

# Predictors used to explain next-quarter revenue growth from prior investment.
GROWTH_FEATURES = [
    "revenue_growth_yoy",
    "rd_growth_yoy",
    "capex_growth_yoy",
    "rd_intensity",
    "capex_intensity",
    "operating_margin",
    "fcf_margin",
    "stock_return_quarter",
    "ticker_googl",
]

ANOMALY_FEATURES = ["daily_return", "intraday_range", "volume_change", "volatility_5d"]


def quarter_ordinal(key: Any) -> int:
    """Return a strictly increasing ordinal for ``YYYY-Qn`` keys."""
    match = _QUARTER_PATTERN.match(str(key or ""))
    if match is None:
        raise ValueError(f"Invalid calendar quarter: {key!r}")
    year, quarter = int(match.group(1)), int(match.group(2))
    return year * 4 + (quarter - 1)


def next_quarter_key(key: str) -> str:
    ordinal = quarter_ordinal(key) + 1
    return f"{ordinal // 4}-Q{ordinal % 4 + 1}"


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _metric_value(metrics: dict[str, Any], name: str) -> float | None:
    metric = metrics.get(name)
    if not isinstance(metric, dict):
        return None
    return _number(metric.get("value"))


def build_quarter_panel(financials: dict[str, Any]) -> pd.DataFrame:
    """Flatten ``financials.quarters`` into an analysis panel.

    Revenue is kept in million USD (the unit of the published contract);
    derived metrics are ratios and stay unscaled.
    """
    rows: list[dict[str, Any]] = []
    for quarter in financials.get("quarters", []):
        if not isinstance(quarter, dict):
            continue
        metrics = quarter.get("metrics")
        derived = quarter.get("derived_metrics")
        if not isinstance(metrics, dict):
            metrics = {}
        if not isinstance(derived, dict):
            derived = {}
        revenue = _metric_value(metrics, "revenue")
        if revenue is None or revenue <= 0:
            continue
        key = quarter.get("calendar_key")
        rows.append(
            {
                "ticker": str(quarter.get("ticker")),
                "calendar_key": key,
                "ordinal": quarter_ordinal(key),
                "revenue_musd": revenue,
                "revenue_growth_yoy": _number(derived.get("revenue_growth_yoy")),
                "operating_margin": _number(derived.get("operating_margin")),
                "fcf_margin": _number(derived.get("fcf_margin")),
                "rd_intensity": _number(derived.get("rd_intensity")),
                "capex_intensity": _number(derived.get("capex_intensity")),
                "rd_growth_yoy": _number(derived.get("rd_growth_yoy")),
                "capex_growth_yoy": _number(derived.get("capex_growth_yoy")),
                "stock_return_quarter": _number(derived.get("stock_return_quarter")),
            }
        )
    if not rows:
        raise ValueError("financials.json has no usable quarterly rows")
    panel = pd.DataFrame(rows)
    panel["ticker_googl"] = (panel["ticker"] == "GOOGL").astype(float)
    return panel.sort_values(["ticker", "ordinal"]).reset_index(drop=True)


def add_forecast_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Attach lag, seasonality, YoY growth and one-quarter-ahead targets."""
    frames: list[pd.DataFrame] = []
    for ticker, group in panel.groupby("ticker", sort=True):
        frame = group.sort_values("ordinal").copy()
        revenue_by_ordinal = {
            int(row.ordinal): float(row.revenue_musd) for row in frame.itertuples()
        }
        log_by_ordinal = {
            ordinal: math.log(value)
            for ordinal, value in revenue_by_ordinal.items()
            if value > 0
        }

        def log_at(ordinal: int) -> float | None:
            return log_by_ordinal.get(ordinal)

        def growth_at(ordinal: int) -> float | None:
            current = revenue_by_ordinal.get(ordinal)
            previous = revenue_by_ordinal.get(ordinal - 4)
            if current is None or previous is None or previous <= 0:
                return None
            return current / previous - 1

        frame["log_revenue"] = frame["revenue_musd"].map(math.log)
        frame["log_lag1"] = frame["ordinal"].map(lambda value: log_at(int(value) - 1))
        frame["log_lag2"] = frame["ordinal"].map(lambda value: log_at(int(value) - 2))
        frame["seasonal_base"] = frame["ordinal"].map(lambda value: log_at(int(value) - 3))
        frame["target_log_revenue"] = frame["ordinal"].map(
            lambda value: log_at(int(value) + 1)
        )
        frame["target_growth_yoy"] = frame["ordinal"].map(
            lambda value: growth_at(int(value) + 1)
        )
        frame["revenue_growth_yoy"] = frame["ordinal"].map(
            lambda value: growth_at(int(value))
        )

        next_quarter = (frame["ordinal"] + 1) % 4
        radians = 2 * np.pi * next_quarter / 4
        frame["sin_next"] = np.sin(radians)
        frame["cos_next"] = np.cos(radians)
        frame["lag1"] = frame["log_lag1"]
        frame["lag2"] = frame["log_lag2"]
        frames.append(frame)

    combined = pd.concat(frames, ignore_index=True)
    return combined.sort_values(["ordinal", "ticker"]).reset_index(drop=True)


def forecast_matrix(
    panel: pd.DataFrame, features: list[str] | None = None
) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Return the rows, X and y used by the revenue forecast model."""
    selected = features or FORECAST_FEATURES
    required = [*selected, "target_log_revenue", "seasonal_base", "log_lag1"]
    data = panel.dropna(subset=required).copy()
    data = data.sort_values(["ordinal", "ticker"]).reset_index(drop=True)
    if data.empty:
        raise ValueError("No complete forecast rows in the snapshot")
    matrix = data[selected].to_numpy(dtype=float)
    target = data["target_log_revenue"].to_numpy(dtype=float)
    return data, matrix, target


def growth_matrix(
    panel: pd.DataFrame, features: list[str] | None = None
) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Return the rows, X and y used by the investment-to-growth model."""
    selected = features or GROWTH_FEATURES
    required = [*selected, "target_growth_yoy"]
    data = panel.dropna(subset=required).copy()
    data = data.sort_values(["ordinal", "ticker"]).reset_index(drop=True)
    if data.empty:
        raise ValueError("No complete growth rows in the snapshot")
    matrix = data[selected].to_numpy(dtype=float)
    target = data["target_growth_yoy"].to_numpy(dtype=float)
    return data, matrix, target


def forecast_origin_rows(panel: pd.DataFrame) -> pd.DataFrame:
    """Latest complete feature row per ticker, used to forecast the next quarter."""
    rows: list[pd.Series] = []
    for _, group in panel.groupby("ticker", sort=True):
        frame = group.sort_values("ordinal")
        complete = frame.dropna(subset=FORECAST_FEATURES)
        if complete.empty:
            continue
        rows.append(complete.iloc[-1])
    if not rows:
        raise ValueError("No forecast origin with a complete feature row")
    return pd.DataFrame(rows)


def build_segment_observations(financials: dict[str, Any]) -> pd.DataFrame:
    """Build segment-quarter observations with YoY growth and revenue share.

    Only revenue rows that the pipeline marked ``comparable=true`` are used.
    A ``low`` quality row is kept only when it is a Q4 derived from the 10-K
    arithmetic identity (``derived=true``), mirroring quality mode B; every
    other low-quality row is excluded. Segment schemes are never mixed: the
    growth lookup stays inside the same (ticker, segment, scheme) trajectory.
    """
    quarters = financials.get("quarters", [])
    totals: dict[tuple[str, str], float] = {}
    ordinals: dict[tuple[str, str], int] = {}
    for quarter in quarters:
        if not isinstance(quarter, dict):
            continue
        metrics = quarter.get("metrics")
        revenue = _metric_value(metrics if isinstance(metrics, dict) else {}, "revenue")
        if revenue is None or revenue <= 0:
            continue
        key = (str(quarter.get("ticker")), str(quarter.get("calendar_key")))
        totals[key] = revenue
        ordinals[key] = quarter_ordinal(quarter.get("calendar_key"))

    rows: list[dict[str, Any]] = []
    for segment in financials.get("segments", []):
        if not isinstance(segment, dict):
            continue
        if segment.get("metric") != "revenue":
            continue
        if segment.get("comparable") is not True:
            continue
        quality = str(segment.get("quality_flag", "ok"))
        if quality != "ok" and not (quality == "low" and segment.get("derived") is True):
            continue
        value = _number(segment.get("value_musd"))
        ticker = str(segment.get("ticker"))
        key = str(segment.get("calendar_key"))
        if value is None or value <= 0:
            continue
        total = totals.get((ticker, key))
        if total is None or total <= 0:
            continue
        rows.append(
            {
                "ticker": ticker,
                "segment_name": str(segment.get("segment_name")),
                "segment_scheme": str(segment.get("segment_scheme")),
                "calendar_key": key,
                "ordinal": ordinals[(ticker, key)],
                "value_musd": value,
                "share": value / total,
            }
        )

    if not rows:
        return pd.DataFrame(
            columns=[
                "ticker",
                "segment_name",
                "segment_scheme",
                "calendar_key",
                "ordinal",
                "value_musd",
                "share",
                "growth",
                "log_value",
            ]
        )

    observations = pd.DataFrame(rows)
    growth_by_index: dict[int, float | None] = {}
    for _, group in observations.groupby(
        ["ticker", "segment_name", "segment_scheme"], sort=True
    ):
        by_ordinal = {
            int(row.ordinal): float(row.value_musd) for row in group.itertuples()
        }
        for index, row in group.iterrows():
            previous = by_ordinal.get(int(row["ordinal"]) - 4)
            growth_by_index[index] = (
                None
                if previous is None or previous <= 0
                else float(row["value_musd"]) / previous - 1
            )
    observations["growth"] = [growth_by_index.get(index) for index in observations.index]
    observations["log_value"] = np.log10(observations["value_musd"])
    return observations.sort_values(
        ["ticker", "segment_name", "ordinal"]
    ).reset_index(drop=True)


def build_daily_features(price_rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Derive the daily market features used by Isolation Forest."""
    frame = pd.DataFrame(price_rows)
    required = {"date", "adj_close", "high", "low", "close", "volume"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(
            "Price rows are missing columns: " + ", ".join(sorted(missing))
        )
    frame = frame.sort_values("date").reset_index(drop=True)
    frame["adj_close"] = pd.to_numeric(frame["adj_close"], errors="coerce")
    for column in ("high", "low", "close", "volume"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame[frame["adj_close"] > 0].copy()
    frame["daily_return"] = frame["adj_close"].pct_change()
    frame["intraday_range"] = (frame["high"] - frame["low"]) / frame["close"]
    volume = frame["volume"].where(frame["volume"] > 0)
    frame["volume_change"] = np.log(volume).diff()
    frame["volatility_5d"] = frame["daily_return"].rolling(5).std()
    frame = frame.dropna(subset=ANOMALY_FEATURES)
    return frame.reset_index(drop=True)
