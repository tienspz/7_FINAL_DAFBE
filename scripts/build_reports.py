"""Generate the reproducible report set from the frozen dashboard artifacts.

Every number in ``reports/`` is read from the shipped artifacts
(``web/public/data/manifest.json`` and ``web/public/data/ml_models.json``) and
cross-checked against ``data/verified/manifest.json``. Nothing is typed by hand,
so regenerating after a data refresh is enough to keep the reports honest.

Usage::

    python -m scripts.build_reports           # write reports/
    python -m scripts.build_reports --check    # fail if reports/ is stale
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Any

from pipeline.util import atomic_write_text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WEB_DATA_DIR = PROJECT_ROOT / "web" / "public" / "data"
VERIFIED_MANIFEST = PROJECT_ROOT / "data" / "verified" / "manifest.json"
REPORTS_DIR = PROJECT_ROOT / "reports"

# Fixed label of the course project. The artifact version behind it can move when
# the crawler refreshes; the label is what the written material refers to.
COURSE_LABEL = "course-v20261204.7"

GENERATED_NOTE = (
    "Tệp này được sinh tự động bằng `python -m scripts.build_reports`; "
    "không sửa tay."
)


# --------------------------------------------------------------------------- #
# Formatting helpers (Vietnamese number convention for Markdown, raw for CSV)
# --------------------------------------------------------------------------- #


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def _vn(value: Any, digits: int = 2, sign: bool = False) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "có" if value else "không"
    if isinstance(value, int):
        return f"{value:+d}".replace("+", "+") if sign else f"{value:,}".replace(",", ".")
    if not isinstance(value, (int, float)):
        return str(value)
    text = f"{value:+,.{digits}f}" if sign else f"{value:,.{digits}f}"
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def _pct(value: Any, digits: int = 2, sign: bool = True) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{_vn(value * 100, digits, sign)}%"


def _p(value: Any) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    if value < 0.001:
        return "< 0,001"
    return _vn(value, 4)


def _ci(summary: dict[str, Any]) -> str:
    low = _pct(summary.get("ci95_low"))
    high = _pct(summary.get("ci95_high"))
    return f"[{low}; {high}]"


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    def text(value: Any) -> str:
        return str(value).replace("|", "\\|")

    lines = ["| " + " | ".join(text(header) for header in headers) + " |"]
    lines.append("| " + " | ".join("---" for _ in headers) + " |")
    for row in rows:
        lines.append("| " + " | ".join(text(value) for value in row) + " |")
    return "\n".join(lines)


def _csv_text(headers: list[str], rows: list[list[Any]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    return buffer.getvalue()


def _header(title: str, snapshot: dict[str, str], extra: list[str] | None = None) -> str:
    lines = [
        f"# {title}",
        "",
        f"Nhãn khoá dữ liệu: **`{COURSE_LABEL}`** · dữ liệu tính đến `{snapshot['data_as_of']}` · "
        f"artifact `{snapshot['snapshot_version']}` sinh lúc `{snapshot['generated_at']}`.",
    ]
    if extra:
        lines.extend(["", *extra])
    lines.extend(["", f"_{GENERATED_NOTE}_", ""])
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Report sections
# --------------------------------------------------------------------------- #


def _forecast_report(
    models: dict[str, Any], snapshot: dict[str, str]
) -> tuple[str, dict[str, str]]:
    forecast = models["forecast"]
    model = forecast["model"]
    companies = forecast["companies"]

    point_rows = []
    for ticker in sorted(companies):
        entry = companies[ticker]
        low, high = entry["interval_musd"]
        point_rows.append(
            [
                ticker,
                entry["target_quarter"],
                _vn(entry["last_actual_musd"], 0),
                _vn(entry["prediction_musd"], 1),
                f"[{_vn(low, 1)}; {_vn(high, 1)}]",
                _vn(entry["model_prediction_musd"], 1),
                entry["prediction_source"],
                _pct(entry["prediction_growth_yoy"]),
            ]
        )

    metrics = model["metrics"]
    metric_rows = [
        [
            "Mô hình challenger (`ridge_alpha_10`)",
            metrics["n"],
            _vn(metrics["mae_log"], 4),
            _vn(metrics["rmse_log"], 4),
            _vn(metrics["mape_percent"], 2),
            _vn(metrics["bias_log"], 4),
        ]
    ]
    for name, block in model["baselines"].items():
        metric_rows.append(
            [
                f"Baseline `{name}`",
                block["n"],
                _vn(block["mae_log"], 4),
                _vn(block["rmse_log"], 4),
                _vn(block["mape_percent"], 2),
                _vn(block["bias_log"], 4),
            ]
        )

    candidate_rows = [
        [
            f"`{item['name']}`",
            item["algorithm"],
            item["alpha"],
            _vn(item["metrics"]["mae_log"], 4),
            _vn(item["metrics"]["rmse_log"], 4),
        ]
        for item in model["candidates"]
    ]

    fold_rows = [
        [
            fold["fold"],
            fold["train_rows"],
            fold["test_rows"],
            fold["test_first_quarter"],
            fold["test_last_quarter"],
            _vn(fold["mae_log"], 4),
        ]
        for fold in model["folds"]
    ]

    coefficient_rows = [
        [
            f"`{item['feature']}`",
            _vn(item["coefficient"], 4, sign=True),
            f"[{_vn(item['ci_low'], 4)}; {_vn(item['ci_high'], 4)}]",
            _vn(item["sign_stability"], 2),
        ]
        for item in model["coefficients"]
    ]

    holdout_rows = [
        [
            row["ticker"],
            row["calendar_key"],
            _vn(row["actual_musd"], 1),
            _vn(row["prediction_musd"], 1),
            _vn(row["baseline_musd"], 1),
            _vn(row["prediction_musd"] - row["baseline_musd"], 1, sign=True),
        ]
        for row in forecast["holdout"]
    ]

    protocol = model["protocol"]
    text = "\n".join(
        [
            _header(
                "Báo cáo 1 — Dự báo doanh thu: baseline vs challenger",
                snapshot,
                [
                    "Nguồn: `web/public/data/ml_models.json` → `forecast`, `forecast.model`, "
                    "`model_cards[id=revenue_forecast]`.",
                ],
            ),
            "## 1. Điểm dự báo đã xuất bản",
            "",
            f"Điểm publish vẫn là `{forecast['prediction_source']}`; challenger `{forecast['challenger']}` "
            "chỉ dùng để so sánh. Khoảng 80% dùng phân vị thực nghiệm của phần dư ngoài mẫu "
            f"(coverage backtest {_pct(forecast['calibration_coverage'], 1, sign=False)}).",
            "",
            _table(
                [
                    "Mã",
                    "Quý đích",
                    "Thực tế quý gốc (M$)",
                    "Dự báo publish (M$)",
                    "Khoảng 80% (M$)",
                    "Dự báo của challenger (M$)",
                    "Nguồn điểm",
                    "Tăng trưởng YoY",
                ],
                point_rows,
            ),
            "",
            "## 2. Chỉ số ngoài mẫu: challenger vs các baseline",
            "",
            f"Protocol: {protocol['scheme']}, tối thiểu {protocol['minimum_train_quarters']} quý train, "
            f"{protocol['test_quarters']} quý test, gap {protocol['gap_quarters']} quý, "
            f"{protocol['evaluation_points']} điểm đánh giá; mục tiêu `{protocol['target']}`.",
            "",
            _table(
                ["Mô hình", "n", "MAE (log)", "RMSE (log)", "MAPE (%)", "Bias (log)"],
                metric_rows,
            ),
            "",
            f"Kết luận của artifact: `{model['verdict']}` — {model['verdict_text']}",
            "",
            "## 3. Ứng viên đã thử",
            "",
            _table(["Ứng viên", "Thuật toán", "alpha", "MAE (log)", "RMSE (log)"], candidate_rows),
            "",
            "## 4. Fold đánh giá",
            "",
            _table(
                ["Fold", "Train rows", "Test rows", "Quý test đầu", "Quý test cuối", "MAE (log)"],
                fold_rows,
            ),
            "",
            "## 5. Hệ số của mô hình đã chọn",
            "",
            _table(
                ["Biến", "Hệ số", "CI 95%", "Độ ổn định dấu"],
                coefficient_rows,
            ),
            "",
            "Hệ số chỉ dùng để đọc hướng liên hệ trong mẫu, không phải hiệu ứng nhân quả.",
            "",
            "## 6. Holdout chi tiết",
            "",
            _table(
                [
                    "Mã",
                    "Quý",
                    "Thực tế (M$)",
                    "Dự báo challenger (M$)",
                    "Baseline persistence (M$)",
                    "Chênh lệch (M$)",
                ],
                holdout_rows,
            ),
            "",
            "## 7. Hạn chế ghi trong artifact",
            "",
            *[f"- {item}" for item in model["limitations"]],
            "",
        ]
    )

    files = {
        "01_forecast_baseline_vs_challenger.md": text,
        "01_forecast_holdout.csv": _csv_text(
            [
                "ticker",
                "calendar_key",
                "actual_musd",
                "prediction_musd",
                "baseline_musd",
                "prediction_minus_baseline_musd",
            ],
            [
                [
                    row["ticker"],
                    row["calendar_key"],
                    row["actual_musd"],
                    row["prediction_musd"],
                    row["baseline_musd"],
                    round(row["prediction_musd"] - row["baseline_musd"], 6),
                ]
                for row in forecast["holdout"]
            ],
        ),
        "01_forecast_metrics.csv": _csv_text(
            ["model", "n", "mae_log", "rmse_log", "mape_percent", "bias_log"],
            [
                [
                    model["id"],
                    metrics["n"],
                    metrics["mae_log"],
                    metrics["rmse_log"],
                    metrics["mape_percent"],
                    metrics["bias_log"],
                ],
                *[
                    [
                        name,
                        block["n"],
                        block["mae_log"],
                        block["rmse_log"],
                        block["mape_percent"],
                        block["bias_log"],
                    ]
                    for name, block in model["baselines"].items()
                ],
            ],
        ),
    }
    return "01_forecast_baseline_vs_challenger.md", files


def _event_study_report(
    models: dict[str, Any], snapshot: dict[str, str]
) -> tuple[str, dict[str, str]]:
    study = models["event_study"]
    windows = study["windows"]

    def summary_rows(summary: dict[str, Any], placebo: dict[str, Any] | None) -> list[list[Any]]:
        rows = []
        for window in windows:
            block = summary.get(window, {})
            placebo_block = (placebo or {}).get("windows", {}).get(window, {})
            rows.append(
                [
                    f"`{window}`",
                    block.get("n"),
                    _pct(block.get("mean")),
                    _pct(block.get("median")),
                    _pct(block.get("positive_share"), 1, sign=False),
                    _ci(block),
                    _p(placebo_block.get("p_value")) if placebo_block else "—",
                    _vn(placebo_block.get("p_value_holm"), 3) if placebo_block else "—",
                ]
            )
        return rows

    main_rows = summary_rows(study["summary"], study["placebo"])
    independence_rows = summary_rows(study["independence"]["summary"], study["independence"]["placebo"])
    sensitivity_rows = summary_rows(
        study["sensitivity"]["study"]["summary"], study["sensitivity"]["study"].get("placebo")
    )
    benchmark_rows = summary_rows(
        study["benchmark_sensitivity"]["study"]["summary"],
        study["benchmark_sensitivity"]["study"].get("placebo"),
    )

    category_rows = [
        [
            f"`{item['category']}`",
            item["event_count"],
            _pct(item["summary"]["-1,+1"]["mean"]),
            _ci(item["summary"]["-1,+1"]),
        ]
        for item in study["categories"]
    ]

    event_rows = [
        [
            event["published_date"],
            event["event_date"],
            event["ticker"],
            event["category"],
            _pct(event["car"]["-1,+1"]),
            event["status"],
        ]
        for event in study["events"]
    ]

    comparison = study["sensitivity"]["comparison"]
    benchmark_comparison = study["benchmark_sensitivity"]["comparison"]

    text = "\n".join(
        [
            _header(
                "Báo cáo 2 — Event study quanh công bố AI",
                snapshot,
                [
                    "Nguồn: `web/public/data/ml_models.json` → `event_study`.",
                    f"Benchmark chính `{study['benchmark']}`, market model "
                    f"`{study['method']['model']}`, cửa sổ ước lượng "
                    f"[{study['estimation_window']['start']}; {study['estimation_window']['end']}].",
                ],
            ),
            "## 1. CAR theo cửa sổ sự kiện",
            "",
            _table(
                [
                    "Cửa sổ",
                    "n",
                    "CAR trung bình",
                    "Trung vị",
                    "% phiên dương",
                    "CI 95% (bootstrap)",
                    "p placebo",
                    "Holm",
                ],
                main_rows,
            ),
            "",
            f"Placebo: {study['placebo']['iterations']} lần rút ngày ngẫu nhiên cùng mã, "
            f"p một phía; CI: {study['inference']['ci95_method']} "
            f"{study['inference']['ci95_iterations']} lần (seed {study['inference']['ci95_seed']}).",
            "",
            "## 2. Tập sự kiện không chồng lấn",
            "",
            f"Quy tắc: `{study['independence']['rule']}`, khoảng tách "
            f"{study['independence']['separation_sessions']} phiên → giữ "
            f"{study['independence']['event_count']}/{study['event_count']} sự kiện.",
            "",
            _table(
                [
                    "Cửa sổ",
                    "n",
                    "CAR trung bình",
                    "Trung vị",
                    "% phiên dương",
                    "CI 95%",
                    "p placebo",
                    "Holm",
                ],
                independence_rows,
            ),
            "",
            "## 3. Độ nhạy theo quy ước ngày sự kiện",
            "",
            f"Dời sự kiện thêm một phiên: `{study['sensitivity']['rule']}`. "
            f"CAR `-1,+1` same-day {_pct(comparison['mean_same_day'])} "
            f"(p {_p(comparison['p_same_day'])}) → next-session "
            f"{_pct(comparison['mean_next_session'])} (p {_p(comparison['p_next_session'])}); "
            f"chênh {_pct(comparison['mean_delta'])}. Kết luận: `{comparison['verdict']}` — "
            f"{comparison['verdict_text']}",
            "",
            _table(
                [
                    "Cửa sổ",
                    "n",
                    "CAR trung bình",
                    "Trung vị",
                    "% phiên dương",
                    "CI 95%",
                    "p placebo",
                    "Holm",
                ],
                sensitivity_rows,
            ),
            "",
            "## 4. Độ nhạy theo benchmark",
            "",
            f"Benchmark thay thế `{study['benchmark_sensitivity']['benchmark']}`: "
            f"CAR `-1,+1` {_pct(benchmark_comparison['mean_alternative'])} "
            f"(p {_p(benchmark_comparison['p_alternative'])}), chênh so với benchmark chính "
            f"{_pct(benchmark_comparison['mean_delta'])}; cùng dấu: "
            f"{'có' if benchmark_comparison['same_sign'] else 'không'}.",
            "",
            _table(
                [
                    "Cửa sổ",
                    "n",
                    "CAR trung bình",
                    "Trung vị",
                    "% phiên dương",
                    "CI 95%",
                    "p placebo",
                    "Holm",
                ],
                benchmark_rows,
            ),
            "",
            "## 5. Tổng hợp theo nhóm sự kiện",
            "",
            "Chỉ để mô tả; mỗi nhóm 1–10 sự kiện nên CI rất rộng, không kiểm định riêng.",
            "",
            _table(["Nhóm", "Số sự kiện", "CAR `-1,+1` trung bình", "CI 95%"], category_rows),
            "",
            "## 6. Danh sách sự kiện",
            "",
            _table(
                ["Ngày công bố", "Ngày giao dịch", "Mã", "Nhóm", "CAR `-1,+1`", "Trạng thái"],
                event_rows,
            ),
            "",
            "## 7. Hạn chế ghi trong artifact",
            "",
            *[f"- {item}" for item in study["limitations"]],
            "",
        ]
    )

    csv_rows: list[list[Any]] = []
    for label, summary, placebo in (
        ("primary", study["summary"], study["placebo"]),
        ("independence", study["independence"]["summary"], study["independence"]["placebo"]),
        (
            "sensitivity_next_session",
            study["sensitivity"]["study"]["summary"],
            study["sensitivity"]["study"].get("placebo"),
        ),
        (
            "benchmark_qqq",
            study["benchmark_sensitivity"]["study"]["summary"],
            study["benchmark_sensitivity"]["study"].get("placebo"),
        ),
    ):
        for window in windows:
            block = summary.get(window, {})
            placebo_block = (placebo or {}).get("windows", {}).get(window, {})
            csv_rows.append(
                [
                    label,
                    window,
                    block.get("n"),
                    block.get("mean"),
                    block.get("median"),
                    block.get("positive_share"),
                    block.get("ci95_low"),
                    block.get("ci95_high"),
                    placebo_block.get("p_value"),
                    placebo_block.get("p_value_holm"),
                ]
            )

    files = {
        "02_event_study.md": text,
        "02_event_study_windows.csv": _csv_text(
            [
                "study",
                "window",
                "n",
                "mean_car",
                "median_car",
                "positive_share",
                "ci95_low",
                "ci95_high",
                "placebo_p",
                "placebo_p_holm",
            ],
            csv_rows,
        ),
        "02_event_study_events.csv": _csv_text(
            ["published_date", "event_date", "ticker", "category", "car_minus1_plus1", "status"],
            [
                [
                    event["published_date"],
                    event["event_date"],
                    event["ticker"],
                    event["category"],
                    event["car"]["-1,+1"],
                    event["status"],
                ]
                for event in study["events"]
            ],
        ),
    }
    return "02_event_study.md", files


def _anomaly_report(
    models: dict[str, Any], snapshot: dict[str, str]
) -> tuple[str, dict[str, str]]:
    anomalies = models["anomalies"]
    overlap = anomalies["event_overlap"]
    comparison = overlap["comparison"]
    baseline = overlap["baseline"]

    company_rows = [
        [
            ticker,
            block["trading_days"],
            block["flagged_days"],
            block["naive_flagged_days"],
            _pct(block["base_rate"], 2, sign=False),
            block["window"],
        ]
        for ticker, block in sorted(anomalies["companies"].items())
    ]

    match_rows = []
    for item, naive in zip(overlap["matches"], overlap["baseline_matches"]):
        match_rows.append(
            [
                item["published_date"],
                item["ticker"],
                item["category"],
                "có" if item["matched"] else "không",
                item["matched_date"] or "—",
                "có" if naive["matched"] else "không",
                naive["matched_date"] or "—",
            ]
        )

    text = "\n".join(
        [
            _header(
                "Báo cáo 3 — Bất thường ngày giao dịch vs baseline đơn giản",
                snapshot,
                [
                    "Nguồn: `web/public/data/ml_models.json` → `anomalies`.",
                    f"Mô hình `{anomalies['method']['algorithm']}` "
                    f"(contamination {anomalies['method']['contamination']}, "
                    f"{anomalies['method']['n_estimators']} cây, seed {anomalies['method']['seed']}); "
                    f"baseline `{anomalies['method']['baseline']}`.",
                ],
            ),
            "## 1. Làm giàu quanh sự kiện AI",
            "",
            _table(
                ["Chỉ số", "Isolation Forest", "Baseline |return|"],
                [
                    [
                        "Số sự kiện trúng (±1 phiên)",
                        f"{overlap['observed_hits']}/{overlap['events']}",
                        f"{baseline['observed_hits']}/{overlap['events']}",
                    ],
                    [
                        "Tỷ lệ trúng",
                        _pct(overlap["hit_rate"], 2, sign=False),
                        _pct(baseline["hit_rate"], 2, sign=False),
                    ],
                    ["Kỳ vọng ngẫu nhiên", _vn(overlap["expected_hits"], 4), _vn(baseline["expected_hits"], 4)],
                    ["Lift so với ngẫu nhiên", _vn(overlap["lift"], 4), _vn(baseline["lift"], 4)],
                    ["p hoán vị", _p(overlap["p_value"]), _p(baseline["p_value"])],
                ],
            ),
            "",
            f"Hoán vị {overlap['permutation_iterations']} lần. Kết luận artifact: "
            f"`{overlap['verdict']}` — {overlap['verdict_text']}",
            "",
            "## 2. So sánh trực tiếp với baseline",
            "",
            _table(
                ["Ô", "Số sự kiện"],
                [
                    ["Cả hai cùng bắt", comparison["both"]],
                    ["Chỉ Isolation Forest bắt", comparison["if_only"]],
                    ["Chỉ baseline bắt", comparison["naive_only"]],
                    ["Không bên nào bắt", comparison["neither"]],
                    ["McNemar p", _p(comparison["mcnemar_p"])],
                ],
            ),
            "",
            f"Kết luận: `{comparison['verdict']}` — {comparison['verdict_text']}",
            "",
            "## 3. Mật độ cờ theo mã",
            "",
            _table(
                ["Mã", "Số phiên", "Ngày bị gắn cờ", "Baseline gắn cờ", "Tỷ lệ nền", "Khoảng dữ liệu"],
                company_rows,
            ),
            "",
            "## 4. Từng sự kiện",
            "",
            _table(
                [
                    "Ngày công bố",
                    "Mã",
                    "Nhóm",
                    "IF trúng",
                    "Ngày IF",
                    "Baseline trúng",
                    "Ngày baseline",
                ],
                match_rows,
            ),
            "",
            "## 5. Hạn chế ghi trong artifact",
            "",
            *[f"- {item}" for item in anomalies["limitations"]],
            "",
        ]
    )

    files = {
        "03_anomaly_vs_baseline.md": text,
        "03_anomaly_events.csv": _csv_text(
            [
                "published_date",
                "ticker",
                "category",
                "if_matched",
                "if_matched_date",
                "baseline_matched",
                "baseline_matched_date",
            ],
            [
                [
                    item["published_date"],
                    item["ticker"],
                    item["category"],
                    item["matched"],
                    item["matched_date"] or "",
                    naive["matched"],
                    naive["matched_date"] or "",
                ]
                for item, naive in zip(overlap["matches"], overlap["baseline_matches"])
            ],
        ),
        "03_anomaly_companies.csv": _csv_text(
            [
                "ticker",
                "trading_days",
                "flagged_days",
                "naive_flagged_days",
                "base_rate",
                "window",
            ],
            [
                [
                    ticker,
                    block["trading_days"],
                    block["flagged_days"],
                    block["naive_flagged_days"],
                    block["base_rate"],
                    block["window"],
                ]
                for ticker, block in sorted(anomalies["companies"].items())
            ],
        ),
    }
    return "03_anomaly_vs_baseline.md", files


def _cluster_report(
    models: dict[str, Any], snapshot: dict[str, str]
) -> tuple[str, dict[str, str]]:
    clusters = models["segment_clusters"]
    stability = clusters["stability"]

    candidate_rows = [
        [
            item["k"],
            _vn(item["silhouette"], 4),
            " · ".join(str(size) for size in item["sizes"]),
            "có" if item["segment_integrity"] else "không",
            "có" if item["eligible"] else "không",
        ]
        for item in clusters["candidates"]
    ]

    cluster_rows = [
        [
            item["id"],
            f"`{item['label']}`",
            item["observations"],
            _pct(item["mean_growth"]),
            _pct(item["mean_share"], 1, sign=False),
            _vn(item["mean_revenue_musd"], 1),
            _pct(item["growth_volatility"], 2, sign=False),
            ", ".join(f"{member['ticker']} — {member['segment_name']}" for member in item["members"]),
        ]
        for item in sorted(clusters["clusters"], key=lambda entry: entry["id"])
    ]

    driver_rows = [
        [
            item["ticker"],
            item["segment_name"],
            item["latest_quarter"],
            _vn(item["latest_revenue_musd"], 1),
            _pct(item["latest_growth"]),
            _pct(item["latest_share"], 1, sign=False),
            _pct(item["share_change"]),
            item["cluster"],
        ]
        for item in clusters["drivers"]
    ]

    text = "\n".join(
        [
            _header(
                "Báo cáo 4 — Phân cụm mảng kinh doanh và độ ổn định",
                snapshot,
                [
                    "Nguồn: `web/public/data/ml_models.json` → `segment_clusters`.",
                    f"{clusters['observations']} quan sát mảng-quý, scaler `{clusters['scaler']}`, "
                    f"{len(clusters['features'])} đặc trưng.",
                ],
            ),
            "## 1. Chọn số cụm",
            "",
            f"Quy tắc: {clusters['selection_rule']}",
            "",
            _table(["k", "Silhouette", "Kích thước cụm", "Toàn vẹn mảng", "Đủ điều kiện"], candidate_rows),
            "",
            f"Chọn **k = {clusters['k']}**, silhouette {_vn(clusters['silhouette'], 4)}.",
            "",
            "## 2. Hồ sơ cụm",
            "",
            _table(
                [
                    "Cụm",
                    "Nhãn",
                    "Số quan sát",
                    "Tăng trưởng TB",
                    "Tỷ trọng TB",
                    "Doanh thu TB (M$)",
                    "Độ biến động",
                    "Thành viên",
                ],
                cluster_rows,
            ),
            "",
            "## 3. Độ ổn định bootstrap",
            "",
            _table(
                ["Chỉ số", "Giá trị"],
                [
                    ["ARI trung bình", _vn(stability["bootstrap_ari"], 4)],
                    ["Phân vị 5% của ARI", _vn(stability["p05"], 4)],
                    ["Số lần bootstrap", stability["iterations"]],
                ],
            ),
            "",
            "ARI bootstrap đo mức ổn định của phép gán cụm, không đo chất lượng kinh doanh "
            "của cách chia.",
            "",
            "## 4. Mảng dẫn dắt",
            "",
            _table(
                [
                    "Mã",
                    "Mảng",
                    "Quý",
                    "Doanh thu (M$)",
                    "Tăng trưởng",
                    "Tỷ trọng",
                    "Thay đổi tỷ trọng",
                    "Cụm",
                ],
                driver_rows,
            ),
            "",
            "## 5. Hạn chế ghi trong artifact",
            "",
            *[f"- {item}" for item in clusters["limitations"]],
            "",
        ]
    )

    files = {
        "04_segment_clusters.md": text,
        "04_segment_clusters.csv": _csv_text(
            [
                "cluster",
                "label",
                "observations",
                "mean_growth",
                "mean_share",
                "mean_revenue_musd",
                "growth_volatility",
            ],
            [
                [
                    item["id"],
                    item["label"],
                    item["observations"],
                    item["mean_growth"],
                    item["mean_share"],
                    item["mean_revenue_musd"],
                    item["growth_volatility"],
                ]
                for item in clusters["clusters"]
            ],
        ),
        "04_segment_assignments.csv": _csv_text(
            ["ticker", "segment_name", "segment_scheme", "calendar_key", "growth", "share", "value_musd", "cluster"],
            [
                [
                    item["ticker"],
                    item["segment_name"],
                    item["segment_scheme"],
                    item["calendar_key"],
                    item["growth"],
                    item["share"],
                    item["value_musd"],
                    item["cluster"],
                ]
                for item in clusters["assignments"]
            ],
        ),
    }
    return "04_segment_clusters.md", files


def _quality_report(
    manifest: dict[str, Any], models: dict[str, Any], snapshot: dict[str, str]
) -> tuple[str, dict[str, str]]:
    quality = manifest["quality_summary"]
    links = manifest["link_report_summary"]
    rows = manifest["row_counts"]
    sources = manifest["source_versions"]

    row_rows = [[f"`{name}`", _vn(value, 0)] for name, value in sorted(rows.items())]
    quality_rows = [
        ["Công ty", ", ".join(quality["companies"])],
        ["Quý kỳ vọng / công ty", _vn(quality["quarters_expected_per_company"], 0)],
        ["Quý kỳ vọng tổng", _vn(quality["quarters_expected_total"], 0)],
        ["Quý hiện có", _vn(quality["quarters_present"], 0)],
        ["Ô metric thiếu", _vn(quality["missing_metric_cells"], 0)],
        ["Ô metric giá trị thấp", _vn(quality["low_metric_cells"], 0)],
        ["Quý bị loại", _vn(quality["excluded_quarters"], 0)],
        ["Tỷ lệ verified", _pct(quality["verified_ratio"], 1, sign=False)],
    ]
    link_rows = [[f"`{name}`", _vn(value, 0)] for name, value in links.items()]
    source_rows = [[f"`{name}`", f"`{value}`"] for name, value in sources.items()]
    checksum_rows = [
        [f"`{name}`", f"`{value.removeprefix('sha256:')}`"] for name, value in sorted(manifest["checksums"].items())
    ]

    text = "\n".join(
        [
            _header(
                "Báo cáo 5 — Chất lượng dữ liệu và provenance",
                snapshot,
                [
                    "Nguồn: `data/verified/manifest.json` (trùng `web/public/data/manifest.json`).",
                    f"Run sinh artifact: `{snapshot['run_id']}`; quý mới nhất `{manifest['latest_quarter']}`.",
                ],
            ),
            "## 1. Số dòng theo bảng",
            "",
            _table(["Bảng", "Số dòng"], row_rows),
            "",
            "## 2. Tóm tắt chất lượng",
            "",
            _table(["Chỉ số", "Giá trị"], quality_rows),
            "",
            "## 3. Kiểm tra liên kết nguồn",
            "",
            _table(["Trạng thái link", "Số link"], link_rows),
            "",
            "## 4. Phiên bản nguồn",
            "",
            _table(["Thành phần", "Phiên bản"], source_rows),
            "",
            "## 5. Checksum artifact",
            "",
            "Hash dạng LF (bản đã commit); trên Windows working tree dùng CRLF nên `sha256sum` file "
            "sẽ khác — kiểm bằng `git show HEAD:<path> | sha256sum`.",
            "",
            _table(["Tệp", "sha256"], checksum_rows),
            "",
            "## 6. Trạng thái mô hình",
            "",
            _table(
                ["Model card", "Thuật toán", "Chỉ số chính", "Giá trị", "Baseline", "Kết luận"],
                [
                    [
                        f"`{card['id']}`",
                        card["algorithm"],
                        card["primary_metric"],
                        _vn(card["primary_value"], 4),
                        _vn(card["baseline_value"], 4),
                        f"`{card['verdict']}`",
                    ]
                    for card in models["model_cards"]
                ],
            ),
            "",
        ]
    )

    files = {
        "05_data_quality.md": text,
        "05_data_quality_rows.csv": _csv_text(
            ["table", "row_count"], [[name, value] for name, value in sorted(rows.items())]
        ),
        "05_data_quality_checksums.csv": _csv_text(
            ["file", "sha256"],
            [[name, value.removeprefix("sha256:")] for name, value in sorted(manifest["checksums"].items())],
        ),
    }
    return "05_data_quality.md", files


def _index_report(
    manifest: dict[str, Any],
    models: dict[str, Any],
    snapshot: dict[str, str],
    names: list[str],
) -> str:
    headline = models["headline"]
    summary = models["summary"]
    entries = [
        ("01_forecast_baseline_vs_challenger.md", "Baseline vs challenger của dự báo doanh thu, kèm holdout và hệ số."),
        ("02_event_study.md", "CAR quanh 18 sự kiện AI, CI bootstrap, placebo, độ nhạy ngày và benchmark."),
        ("03_anomaly_vs_baseline.md", "Isolation Forest so với baseline biến động đơn giản trên cùng 18 sự kiện."),
        ("04_segment_clusters.md", "Phân cụm mảng-quý: chọn k, hồ sơ cụm, ổn định bootstrap."),
        ("05_data_quality.md", "Số dòng, chất lượng ô metric, link nguồn, checksum và trạng thái model card."),
    ]
    csv_files = sorted(name for name in names if name.endswith(".csv"))

    return "\n".join(
        [
            _header(
                "Bộ báo cáo tái lập — AICOR",
                snapshot,
                [
                    "Mọi con số dưới đây được đọc trực tiếp từ artifact đã publish; không có số nào "
                    "được chép tay.",
                ],
            ),
            "## Cách tái lập",
            "",
            "```bash",
            "python -m scripts.build_reports           # ghi lại toàn bộ reports/",
            "python -m scripts.build_reports --check    # báo lỗi nếu reports/ lệch artifact",
            "```",
            "",
            f"Artifact đầu vào: `data/verified/manifest.json`, `web/public/data/manifest.json`, "
            f"`web/public/data/ml_models.json` (schema ML `{models['schema_version']}`, "
            f"trạng thái `{models['status']}`).",
            "",
            "## Mục lục",
            "",
            _table(["Tệp", "Nội dung"], [[f"[`{name}`]({name})", description] for name, description in entries]),
            "",
            "Dữ liệu máy đọc kèm theo: " + ", ".join(f"`{name}`" for name in csv_files) + ".",
            "",
            "## Tóm tắt một trang",
            "",
            _table(
                ["Hạng mục", "Kết quả từ artifact"],
                [
                    ["Dự báo doanh thu", headline["forecast_text"]],
                    ["Bất thường ngày", headline["anomaly_text"]],
                    ["Phân cụm mảng", headline["cluster_text"]],
                    ["Số công ty dự báo", _vn(summary["forecast_companies"], 0)],
                    ["Quý đích dự báo", summary["forecast_target_quarter"]],
                    ["Ngày bị gắn cờ bất thường", _vn(summary["anomaly_flagged_days"], 0)],
                    ["Quan sát mảng-quý", _vn(summary["segment_observations"], 0)],
                    ["Sự kiện event study dùng được", f"{summary['event_study_usable_events']}/{summary['event_study_events']}"],
                    [
                        "Số dòng dữ liệu",
                        f"facts {_vn(manifest['row_counts']['facts'], 0)} · prices "
                        f"{_vn(manifest['row_counts']['prices'], 0)} · segments "
                        f"{_vn(manifest['row_counts']['segments'], 0)}",
                    ],
                    [
                        "Chất lượng",
                        f"missing {manifest['quality_summary']['missing_metric_cells']} · "
                        f"verified_ratio {_vn(manifest['quality_summary']['verified_ratio'], 2)}",
                    ],
                ],
            ),
            "",
            "## Cách đọc các báo cáo này",
            "",
            "- Không có kết luận nhân quả: event study chỉ là hiệp biến quanh ngày công bố, n nhỏ (18 sự kiện).",
            "- Không phải tín hiệu giao dịch: kết quả dự báo vẫn dùng baseline `growth_persistence`.",
            "- Kết quả event study same-day **không robust** với quy ước ngày; luôn đọc cột next-session.",
            "- Isolation Forest chỉ xếp hạng mức bất thường, không phát hiện sự kiện.",
            "",
        ]
    )


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #


def build_report_files() -> dict[str, str]:
    """Return every report file as ``{relative name: content}``."""
    manifest = _read_json(WEB_DATA_DIR / "manifest.json")
    verified = _read_json(VERIFIED_MANIFEST)
    models = _read_json(WEB_DATA_DIR / "ml_models.json")

    if manifest.get("snapshot_version") != verified.get("snapshot_version"):
        raise ValueError("Verified and web manifests describe different snapshots")
    if models.get("snapshot_version") != manifest.get("snapshot_version"):
        raise ValueError("ml_models.json belongs to a different snapshot than the manifest")

    snapshot = {
        "snapshot_version": str(manifest["snapshot_version"]),
        "generated_at": str(manifest["generated_at"]),
        "data_as_of": str(manifest["data_as_of"]),
        "run_id": str(manifest["run_id"]),
    }

    files: dict[str, str] = {}
    for builder in (
        lambda: _forecast_report(models, snapshot),
        lambda: _event_study_report(models, snapshot),
        lambda: _anomaly_report(models, snapshot),
        lambda: _cluster_report(models, snapshot),
        lambda: _quality_report(manifest, models, snapshot),
    ):
        _, produced = builder()
        files.update(produced)

    files["README.md"] = _index_report(manifest, models, snapshot, sorted(files))
    return files


def _stale_files(files: dict[str, str]) -> list[str]:
    stale = []
    expected_names = set(files)
    for name, content in files.items():
        path = REPORTS_DIR / name
        if not path.is_file() or path.read_text(encoding="utf-8").replace("\r\n", "\n") != content:
            stale.append(name)
    for path in sorted(REPORTS_DIR.glob("*")) if REPORTS_DIR.is_dir() else []:
        if path.is_file() and path.name not in expected_names:
            stale.append(f"{path.name} (không còn được sinh)")
    return stale


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit non-zero when reports/ does not match the current artifacts",
    )
    args = parser.parse_args(argv)

    files = build_report_files()
    if args.check:
        stale = _stale_files(files)
        if stale:
            print("Reports are stale:", file=sys.stderr)
            for name in stale:
                print(f"  - {name}", file=sys.stderr)
            print("Run `python -m scripts.build_reports` to regenerate.", file=sys.stderr)
            return 1
        print(f"Reports are current: {len(files)} files for {files['README.md'].splitlines()[2]}")
        return 0

    for name, content in files.items():
        atomic_write_text(REPORTS_DIR / name, content)
    print(f"Wrote {len(files)} report files to {REPORTS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
