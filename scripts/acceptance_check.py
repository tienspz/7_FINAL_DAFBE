"""Independent acceptance check for AICOR raw/preprocess outputs.

This script does two things:
1. Draws a deterministic, seeded sample of 10 displayed values from the
   dashboard JSON contracts and re-checks each value against its live source
   (SEC companyconcept, SEC XBRL instance, or Yahoo Finance chart API).
2. Checks the dashboard contracts, traceability, reconciliation, quality, and
   SQLite/CSV handoff artifacts.

Usage:
    python -m scripts.acceptance_check
    python -m scripts.acceptance_check --contracts-only
    python -m scripts.acceptance_check --report acceptance-report.md

``--contracts-only`` runs only the offline contract checks. It does not need
``SEC_USER_AGENT``, does not draw or verify the 10 live samples, and never
writes a ``docs/evidence/acceptance_*.json`` file, so it is safe for local
reproduction of the acceptance gate. Contracts that fail only because this
machine lacks gitignored inputs (``TIINGO_API_KEY``, ``data/raw/runs/<run_id>``,
a missing or stale ``data/db/aicor.sqlite``) are reported as
``environment_dependency`` instead of as regressions; their conditions are not
relaxed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import random
import re
import sqlite3
import sys
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import requests
import yaml
from pipeline.http import sec_user_agent

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "web" / "public" / "data"
VERIFIED_DIR = ROOT / "data" / "verified"
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "db" / "aicor.sqlite"
EVIDENCE_DIR = ROOT / "docs" / "evidence"
SEED = 20261104
CIKS = {"MSFT": "0000789019", "GOOGL": "0001652044"}
CORE_METRICS = ["revenue", "operating_income", "net_income", "rd_expense", "capex", "cfo"]
SEGMENT_TAGS = {
    "revenue": {"RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"},
    "operating_income": {"OperatingIncomeLoss"},
}
SESSION = requests.Session()
SESSION.headers.update({"Accept": "application/json, application/xml, */*"})
LAST_REQUEST = 0.0


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def manifest_checksum(path: Path) -> str:
    content = path.read_bytes()
    if path.suffix.lower() == ".json":
        content = content.replace(b"\r\n", b"\n")
    return "sha256:" + sha256_bytes(content)


def check_sqlite_handoff(db_path: Path, manifest: dict[str, Any]) -> tuple[bool, str]:
    if not db_path.exists():
        return False, "database is missing"

    manifest_counts = manifest.get("row_counts", {})
    expected_counts = {
        "facts": manifest_counts.get("facts"),
        "filings": manifest_counts.get("filings"),
        "segments": manifest_counts.get("segments"),
        "company_financials": manifest_counts.get("financial_quarters"),
        "prices": manifest_counts.get("prices"),
    }
    connection = sqlite3.connect(db_path)
    try:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if integrity != ("ok",):
            return False, f"integrity_check={integrity}"

        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        required_tables = set(expected_counts) | {"handoff_metadata"}
        missing_tables = required_tables - tables
        if missing_tables:
            return False, "missing tables: " + ", ".join(sorted(missing_tables))

        counts = {
            table: connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            for table in expected_counts
        }
        metadata_rows = connection.execute(
            "SELECT schema_version, run_id, snapshot_version, data_as_of, generated_at "
            "FROM handoff_metadata"
        ).fetchall()
    except sqlite3.Error as error:
        return False, f"SQLite error: {error}"
    finally:
        connection.close()

    if any(value is None for value in expected_counts.values()):
        return False, f"manifest row counts incomplete: {expected_counts}"
    if counts != expected_counts:
        return False, f"db={counts}, manifest={expected_counts}"

    expected_metadata = (
        "1.0",
        manifest.get("run_id"),
        manifest.get("snapshot_version"),
        manifest.get("data_as_of"),
        manifest.get("generated_at"),
    )
    if len(metadata_rows) != 1:
        return False, f"expected one handoff metadata row, found {len(metadata_rows)}"
    metadata_fields = (
        "schema_version",
        "run_id",
        "snapshot_version",
        "data_as_of",
        "generated_at",
    )
    actual_metadata = dict(zip(metadata_fields, metadata_rows[0]))
    expected_metadata_by_field = dict(zip(metadata_fields, expected_metadata))
    metadata_mismatches = {
        field: (actual_metadata[field], expected_metadata_by_field[field])
        for field in metadata_fields
        if actual_metadata[field] != expected_metadata_by_field[field]
    }
    if metadata_mismatches:
        return False, f"SQLite/manifest metadata mismatch: {metadata_mismatches}"
    if counts.get("company_financials", 0) != 38 or counts.get("prices", 0) <= 0:
        return False, f"invalid handoff core counts: {counts}"

    return True, f"run_id={expected_metadata[1]}, counts={counts}"


def http_get(url: str) -> tuple[requests.Response, str, str]:
    global LAST_REQUEST
    SESSION.headers["User-Agent"] = sec_user_agent()
    elapsed = time.monotonic() - LAST_REQUEST
    if elapsed < 0.25:
        time.sleep(0.25 - elapsed)
    response = SESSION.get(url, timeout=90)
    LAST_REQUEST = time.monotonic()
    response.raise_for_status()
    return response, sha256_bytes(response.content), datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def quarter_end(key: str) -> date:
    year, quarter = key.split("-Q")
    month = int(quarter) * 3
    day = 31 if month in (3, 12) else 30
    return date(int(year), month, day)


def clean_member(value: str) -> str:
    return value.split(":")[-1]


def latest_completed_price_row(
    rows: list[dict[str, Any]], today: date | None = None
) -> dict[str, Any]:
    reference_date = today or date.today()
    completed = [
        row for row in rows if date.fromisoformat(row["date"]) < reference_date
    ]
    if not completed:
        raise ValueError("price history has no completed trading date")
    return max(completed, key=lambda row: row["date"])


def is_usable_financial(metric: dict[str, Any]) -> bool:
    split_adjusted = (
        metric.get("split_adjustment") is not None
        and metric.get("reported_value") is not None
    )
    return bool(
        metric.get("value") is not None
        and not metric.get("derived")
        and (metric.get("quality_flag") == "ok" or split_adjusted)
        and metric.get("accession_number")
        and metric.get("source_url")
        and metric.get("xbrl_tag")
        and "+" not in metric["xbrl_tag"]
        and metric.get("unit") in {"million USD", "USD/shares"}
        and metric.get("verified") is True
    )


def draw_samples(financials: dict[str, Any], rng: random.Random) -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    for ticker in ("MSFT", "GOOGL"):
        rows = [row for row in financials["quarters"] if row["ticker"] == ticker]
        core: dict[str, list[dict[str, Any]]] = {name: [] for name in CORE_METRICS}
        eps: list[dict[str, Any]] = []
        for row in rows:
            for name in CORE_METRICS:
                metric = row["metrics"].get(name)
                if metric and is_usable_financial(metric):
                    core[name].append(
                        {
                            "type": "financial",
                            "ticker": ticker,
                            "metric": name,
                            "calendar_key": row["calendar_key"],
                            "period_end": row["period_end"],
                            "displayed_value": metric["value"],
                            "displayed_unit": metric["unit"],
                            "accession_number": metric["accession_number"],
                            "xbrl_tag": metric["xbrl_tag"],
                            "source_url": metric["source_url"],
                        }
                    )
            metric = row["metrics"].get("eps_diluted")
            if metric and is_usable_financial(metric):
                eps.append(
                    {
                        "type": "financial",
                        "ticker": ticker,
                        "metric": "eps_diluted",
                        "calendar_key": row["calendar_key"],
                        "period_end": row["period_end"],
                        "displayed_value": metric["value"],
                        "displayed_unit": metric["unit"],
                        "accession_number": metric["accession_number"],
                        "xbrl_tag": metric["xbrl_tag"],
                        "source_url": metric["source_url"],
                        "reported_value": metric.get("reported_value"),
                        "split_adjustment": metric.get("split_adjustment"),
                    }
                )
        selected_metrics = rng.sample([name for name, items in core.items() if items], 2)
        for name in selected_metrics:
            samples.append(rng.choice(core[name]))
        samples.append(rng.choice(eps))

    segments = [
        row
        for row in financials["segments"]
        if row.get("value_musd") is not None
        and not row.get("derived")
        and row.get("accession_number")
        and row.get("evidence_url")
        and row.get("segment_member")
    ]
    for ticker in ("MSFT", "GOOGL"):
        picked = rng.choice([row for row in segments if row["ticker"] == ticker])
        samples.append(
            {
                "type": "segment",
                "ticker": ticker,
                "metric": picked["metric"],
                "calendar_key": picked["calendar_key"],
                "period_end": picked["period_end"],
                "segment_scheme": picked["segment_scheme"],
                "segment_name": picked["segment_name"],
                "segment_member": picked["segment_member"],
                "displayed_value": picked["value_musd"],
                "displayed_unit": "million USD",
                "accession_number": picked["accession_number"],
                "source_url": picked["source_url"],
                "evidence_url": picked["evidence_url"],
            }
        )

    for ticker in ("MSFT", "GOOGL"):
        price_payload = load_json(DATA_DIR / "prices" / f"{ticker}.json")
        last_row = latest_completed_price_row(price_payload["rows"])
        field = "close" if ticker == "MSFT" else "adj_close"
        samples.append(
            {
                "type": "price",
                "ticker": ticker,
                "metric": field,
                "trade_date": last_row["date"],
                "displayed_value": last_row[field],
                "displayed_unit": "USD/share",
                "source_url": price_payload["source_url"],
                "evidence_url": price_payload["evidence_url"],
            }
        )
    return samples


def verify_financial(sample: dict[str, Any]) -> dict[str, Any]:
    tag = sample["xbrl_tag"]
    url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{CIKS[sample['ticker']]}/us-gaap/{tag}.json"
    response, digest, fetched_at = http_get(url)
    payload = response.json()
    unit = "USD/shares" if sample["metric"] == "eps_diluted" else "USD"
    ratio = float(sample.get("split_adjustment") or 1.0)
    expected = sample["displayed_value"] * ratio if unit == "USD/shares" else sample["displayed_value"] * 1_000_000
    rows = payload.get("units", {}).get(unit, [])
    candidates = [
        row
        for row in rows
        if row.get("accn") == sample["accession_number"] and row.get("end") == sample["period_end"]
    ]
    if not candidates:
        return {**sample, "result": "fail", "reason": "accession/period not present in companyconcept", "source_url": url, "http_status": response.status_code, "response_sha256": digest, "fetched_at": fetched_at}
    row = min(candidates, key=lambda item: abs(float(item.get("val", 0)) - expected))
    source_value = float(row["val"])
    match = abs(source_value - expected) <= 0.01
    return {
        **sample,
        "result": "ok" if match else "fail",
        "reason": "" if match else "value mismatch",
        "source_url": url,
        "filing_url": sample["source_url"],
        "source_value_native": source_value,
        "source_value_display_unit": source_value if unit == "USD/shares" else round(source_value / 1_000_000, 3),
        "expected_source_value_native": expected,
        "difference": source_value - expected,
        "http_status": response.status_code,
        "response_sha256": digest,
        "fetched_at": fetched_at,
    }


def verify_segment(sample: dict[str, Any]) -> dict[str, Any]:
    response, digest, fetched_at = http_get(sample["evidence_url"])
    root = ET.fromstring(response.content)
    contexts: dict[str, tuple[str | None, str | None, dict[str, str]]] = {}
    for element in root.iter():
        if not element.tag.endswith("}context"):
            continue
        context_id = element.attrib.get("id", "")
        start = end = None
        dimensions: dict[str, str] = {}
        for child in element.iter():
            if child.tag.endswith("}startDate"):
                start = (child.text or "").strip()
            elif child.tag.endswith("}endDate"):
                end = (child.text or "").strip()
            elif child.tag.endswith("}instant"):
                end = (child.text or "").strip()
            elif child.tag.endswith("}explicitMember"):
                dimensions[child.attrib.get("dimension", "")] = (child.text or "").strip()
        contexts[context_id] = (start, end, dimensions)

    expected = sample["displayed_value"] * 1_000_000
    for element in root.iter():
        context_ref = element.attrib.get("contextRef")
        if context_ref not in contexts:
            continue
        _, end, dimensions = contexts[context_ref]
        if end != sample["period_end"] or len(dimensions) != 1:
            continue
        member = clean_member(next(iter(dimensions.values())))
        if member != sample["segment_member"]:
            continue
        local_name = element.tag.split("}")[-1]
        if local_name not in SEGMENT_TAGS.get(sample["metric"], set()):
            continue
        text = (element.text or "").strip()
        if not text:
            continue
        source_value = float(text)
        if abs(source_value - expected) <= 0.01:
            return {
                **sample,
                "result": "ok",
                "reason": "",
                "source_value_native": source_value,
                "source_value_display_unit": round(source_value / 1_000_000, 3),
                "http_status": response.status_code,
                "response_sha256": digest,
                "fetched_at": fetched_at,
            }
    return {**sample, "result": "fail", "reason": "segment fact not found in XBRL instance", "http_status": response.status_code, "response_sha256": digest, "fetched_at": fetched_at}


def verify_price(sample: dict[str, Any]) -> dict[str, Any]:
    response, digest, fetched_at = http_get(sample["evidence_url"])
    payload = response.json()
    result = payload["chart"]["result"][0]
    timestamps = result.get("timestamp", [])
    quote = result.get("indicators", {}).get("quote", [{}])[0]
    adjusted = result.get("indicators", {}).get("adjclose", [{}])[0].get("adjclose", [])
    source_value = None
    for index, timestamp in enumerate(timestamps):
        trade_date = datetime.fromtimestamp(timestamp, tz=timezone.utc).date().isoformat()
        if trade_date != sample["trade_date"]:
            continue
        if sample["metric"] == "close":
            source_value = quote.get("close", [None])[index]
        else:
            source_value = adjusted[index] if index < len(adjusted) else None
        break
    if source_value is None:
        return {**sample, "result": "fail", "reason": "price date not found in Yahoo chart", "source_url": sample["evidence_url"], "http_status": response.status_code, "response_sha256": digest, "fetched_at": fetched_at}
    difference = abs(float(source_value) - float(sample["displayed_value"]))
    relative = difference / max(abs(float(source_value)), 1e-9)
    match = relative <= 0.001
    return {
        **sample,
        "result": "ok" if match else "fail",
        "reason": "" if match else "price differs by more than 0.1%",
        "source_url": sample["evidence_url"],
        "source_value_native": float(source_value),
        "difference": difference,
        "relative_difference": relative,
        "http_status": response.status_code,
        "response_sha256": digest,
        "fetched_at": fetched_at,
    }


def check(name: str, passed: bool, detail: str = "") -> dict[str, Any]:
    return {"name": name, "result": "ok" if passed else "fail", "detail": detail}


def adjusted_close_contract_passed(
    adjusted_checks: list[dict[str, Any]], api_key: str
) -> bool:
    adjusted_by_ticker = {item.get("ticker"): item for item in adjusted_checks}
    if api_key.strip():
        return all(
            adjusted_by_ticker.get(ticker, {}).get("status") in {"ok", "low"}
            and adjusted_by_ticker.get(ticker, {}).get("response_sha256")
            for ticker in ("MSFT", "GOOGL", "SPY", "QQQ")
        )
    return len(adjusted_checks) == 4 and all(
        item.get("status") == "unverified" for item in adjusted_checks
    )


def negative_controls_passed(negative: dict[str, str]) -> bool:
    """R1 must be a bot wall, R3 a soft-404, and R2 must be rejected.

    Only ``R2`` accepts more than one form: it probes a removed SEC concept, so
    the expected ``broken`` (404) is sometimes answered with ``blocked`` when
    SEC rate-limits with a 403. ``R1`` and ``R3`` pin the two classifications
    the verifier relies on (JavaScript-challenge detection and a 200 page with
    no usable content), so they keep their exact results and a change there is
    a real regression signal.
    """
    return (
        negative.get("R1") == "blocked"
        and negative.get("R2") in {"broken", "blocked"}
        and negative.get("R3") == "soft404"
    )


def bt1_window_passed(results: list[dict[str, Any]], data_as_of: str) -> bool:
    """BT1 must cover 2022 onward and stop at the snapshot's ``data_as_of``.

    The upper bound used to be a frozen date, so the gate turned red the first
    time the crawl produced a window ending after it (2026-11-30 vs. the baked
    in 2026-10-31) even though the data was correct. Comparing against the
    manifest keeps the anti-future-data intent without a time bomb.
    """
    if len(results) != 2 or not data_as_of:
        return False
    for result in results:
        start = result.get("window_start") or ""
        end = result.get("window_end") or ""
        if not start or not end:
            return False
        if result.get("n", 0) < 30:
            return False
        if start < "2022-01-01" or end > data_as_of:
            return False
    return True


def contract_checks() -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    required = [
        "manifest.json",
        "overview.json",
        "investor.json",
        "financials.json",
        "ai_analysis.json",
        "decision.json",
        "methodology.json",
        "tests.json",
        "ml_models.json",
        "prices/MSFT.json",
        "prices/GOOGL.json",
        "prices/SPY.json",
        "prices/QQQ.json",
    ]
    missing = [name for name in required if not (DATA_DIR / name).exists()]
    checks.append(check("dashboard_files", not missing, "missing: " + ", ".join(missing) if missing else "all present"))

    manifest = load_json(DATA_DIR / "manifest.json")
    snapshot = manifest.get("snapshot_version")
    metadata_ok = True
    metadata_detail: list[str] = []
    for name in required:
        if name == "manifest.json":
            continue
        obj = load_json(DATA_DIR / name)
        for field in ("schema_version", "snapshot_version", "generated_at"):
            if not obj.get(field):
                metadata_ok = False
                metadata_detail.append(f"{name}:{field}")
        if obj.get("snapshot_version") != snapshot:
            metadata_ok = False
            metadata_detail.append(f"{name}:snapshot_mismatch")
    checks.append(check("json_metadata", metadata_ok, ", ".join(metadata_detail) if metadata_detail else f"snapshot={snapshot}"))

    checksum_failures: list[str] = []
    for name, expected in manifest.get("checksums", {}).items():
        path = DATA_DIR / name
        if not path.exists():
            checksum_failures.append(f"{name}:missing")
            continue
        actual = manifest_checksum(path)
        if actual != expected:
            checksum_failures.append(f"{name}:mismatch")
    checks.append(check("manifest_checksums", not checksum_failures, ", ".join(checksum_failures) if checksum_failures else f"{len(manifest.get('checksums', {}))} files"))

    financials = load_json(DATA_DIR / "financials.json")
    quarters = financials.get("quarters", [])
    per_ticker = {ticker: [row for row in quarters if row["ticker"] == ticker] for ticker in ("MSFT", "GOOGL")}
    expected_metrics = {
        "revenue", "operating_income", "net_income", "rd_expense", "capex", "cfo",
        "income_tax_expense", "pretax_income", "eps_diluted", "total_assets",
        "total_equity", "total_debt", "cash_and_st_investments",
    }
    traceability_ok = True
    traceability_detail: list[str] = []
    for ticker, rows in per_ticker.items():
        if len(rows) != 19:
            traceability_ok = False
            traceability_detail.append(f"{ticker}:quarters={len(rows)}")
        for row in rows:
            if set(row.get("metrics", {})) != expected_metrics:
                traceability_ok = False
                traceability_detail.append(f"{ticker}:{row['calendar_key']}:metrics")
            for name, metric in row.get("metrics", {}).items():
                if metric.get("value") is None or not metric.get("source_url") or not metric.get("accession_number") or not metric.get("xbrl_tag") or metric.get("verified") is not True:
                    traceability_ok = False
                    traceability_detail.append(f"{ticker}:{row['calendar_key']}:{name}:trace")
                if metric.get("quality_flag") == "missing":
                    traceability_ok = False
                    traceability_detail.append(f"{ticker}:{row['calendar_key']}:{name}:missing")
    checks.append(check("financials_38_quarters_with_traceability", len(quarters) == 38 and traceability_ok, ", ".join(traceability_detail[:8]) if traceability_detail else "38 quarters, 13 metrics, 0 missing"))
    keys = [(row["ticker"], row["calendar_key"]) for row in quarters]
    checks.append(check("financials_no_duplicate_quarters", len(keys) == len(set(keys)), f"{len(keys)} rows"))

    googl_eps = {
        row["calendar_key"]: row["metrics"]["eps_diluted"] for row in per_ticker["GOOGL"]
    }
    q1_eps = googl_eps.get("2022-Q1", {})
    adjusted_keys = {
        key for key, metric in googl_eps.items() if metric.get("split_adjustment") is not None
    }
    split_ok = (
        abs(float(q1_eps.get("value") or 0.0) - 1.231) <= 1e-9
        and abs(float(q1_eps.get("reported_value") or 0.0) - 24.62) <= 1e-9
        and float(q1_eps.get("split_adjustment") or 0.0) == 20.0
        and q1_eps.get("quality_flag") == "low"
        and adjusted_keys == {"2022-Q1"}
    )
    checks.append(
        check(
            "googl_pre_split_eps_adjustment",
            split_ok,
            f"adjusted={sorted(adjusted_keys)}, value={q1_eps.get('value')}, reported={q1_eps.get('reported_value')}",
        )
    )
    q4_googl = next(
        (row for row in per_ticker["GOOGL"] if row["calendar_key"] == "2022-Q4"),
        {},
    )
    q4_derived = q4_googl.get("derived_metrics", {})
    trailing_eps = q4_derived.get("eps_trailing_4q")
    trailing_pe = q4_derived.get("pe_trailing")
    trailing_ok = (
        trailing_eps is not None
        and abs(float(trailing_eps) - 4.56) <= 0.001
        and trailing_pe is not None
        and float(trailing_pe) > 0
    )
    checks.append(
        check(
            "googl_2022q4_trailing_eps",
            trailing_ok,
            f"eps_trailing_4q={trailing_eps}, pe_trailing={trailing_pe}",
        )
    )

    segments = financials.get("segments", [])
    segment_ok = bool(segments) and all(row.get("accession_number") and row.get("source_url") and row.get("evidence_url") for row in segments)
    checks.append(check("segment_contract", segment_ok, f"{len(segments)} segment rows"))
    schemes = {(row["ticker"], row["segment_scheme"]) for row in segments}
    checks.append(check("segment_schemes", schemes == {("MSFT", "msft_legacy_3"), ("MSFT", "msft_new_2"), ("GOOGL", "goog_3")}, str(sorted(schemes))))
    msft_new = [row for row in segments if row["ticker"] == "MSFT" and row["segment_scheme"] == "msft_new_2"]
    checks.append(check("msft_segment_break_not_comparable", bool(msft_new) and all(row["comparable"] is False for row in msft_new), f"{len(msft_new)} rows"))
    intelligent_cloud = [
        row
        for row in segments
        if row["ticker"] == "MSFT"
        and row["segment_scheme"] == "msft_legacy_3"
        and row["segment_name"] == "Intelligent Cloud"
        and row["metric"] == "revenue"
    ]
    derived_ic = [row for row in intelligent_cloud if row.get("derived")]
    checks.append(
        check(
            "msft_intelligent_cloud_quarter_coverage",
            len(intelligent_cloud) == 18
            and len(derived_ic) >= 5
            and all(row.get("comparable") is True for row in intelligent_cloud)
            and all(row.get("annual_value_musd") is not None for row in derived_ic),
            f"{len(intelligent_cloud)} legacy quarters, {len(derived_ic)} derived from 10-K annual",
        )
    )

    overview = load_json(DATA_DIR / "overview.json")
    checks.append(check("overview_contract", set(overview.get("kpis", {})) == {"MSFT", "GOOGL"} and overview.get("latest_quarter") == "2026-Q3" and set(overview.get("normalized_prices", {})) == {"MSFT", "GOOGL", "SPY", "QQQ"}, "kpis/normalized/latest_quarter"))

    investor = load_json(DATA_DIR / "investor.json")
    checks.append(check("investor_contract", set(investor.get("price_files", {})) == {"MSFT", "GOOGL", "SPY", "QQQ"} and investor.get("benchmarks") == ["SPY", "QQQ"] and len(investor.get("excess_return_tests", [])) == 2 and len(investor.get("monthly_returns", {})) == 4, "prices/benchmarks/returns"))

    ai = load_json(DATA_DIR / "ai_analysis.json")
    ai_events = ai.get("events") or []
    event_fields = (
        "id", "ticker", "published_date", "title", "category", "source_url",
        "evidence_quote", "content_sha256", "entered_by", "reviewed_by", "review_status",
    )
    events_ok = (
        bool(ai_events)
        and all(all(event.get(field) for field in event_fields) for event in ai_events)
        and all(event.get("review_status") == "verified" and event.get("http_status") == 200 for event in ai_events)
        and all(event.get("ticker") in {"MSFT", "GOOGL"} for event in ai_events)
    )
    empty_state_ok = (not ai_events and bool(ai.get("event_empty_state"))) or (bool(ai_events) and not ai.get("event_empty_state"))
    ai_ok = events_ok and empty_state_ok and "n = 11-15" in " ".join(ai.get("warnings", [])) and set(ai.get("label_definitions", {})) == {"Reported", "Proxy", "Estimated"} and len(ai.get("correlations", [])) == 70
    checks.append(check("ai_analysis_contract", ai_ok, f"{len(ai_events)} verified events, labels, 70 correlations"))

    decision = load_json(DATA_DIR / "decision.json")
    decision_ok = len(decision.get("comparison", [])) == 2 and all(row.get("not_investment_advice") is True for row in decision.get("comparison", [])) and "Không phải khuyến nghị" in decision.get("disclaimer", "")
    checks.append(check("decision_contract", decision_ok, "2 companies, disclaimer, no advice flag"))

    ml = load_json(DATA_DIR / "ml_models.json")
    ml_inputs = ml.get("inputs", {}).get("sha256", {})
    input_hashes_ok = True
    required_hashes = (
        "financials.json",
        "ai_analysis.json",
        "prices/MSFT.json",
        "prices/GOOGL.json",
        "prices/SPY.json",
    )
    optional_hashes = ("prices/QQQ.json",)
    for name in required_hashes:
        expected_hash = ml_inputs.get(name)
        actual_hash = manifest_checksum(DATA_DIR / name).removeprefix("sha256:")
        if not isinstance(expected_hash, str) or len(expected_hash) != 64 or expected_hash != actual_hash:
            input_hashes_ok = False
    for name in optional_hashes:
        if name not in ml_inputs:
            continue
        expected_hash = ml_inputs.get(name)
        actual_hash = manifest_checksum(DATA_DIR / name).removeprefix("sha256:")
        if not isinstance(expected_hash, str) or len(expected_hash) != 64 or expected_hash != actual_hash:
            input_hashes_ok = False
    forecast = ml.get("forecast", {}).get("companies", {})
    forecast_model = ml.get("forecast", {}).get("model", {})
    protocol = forecast_model.get("protocol", {})

    def next_calendar_quarter(key: object) -> str:
        year_text, quarter_text = str(key).split("-Q")
        ordinal = int(year_text) * 4 + int(quarter_text) - 1 + 1
        return f"{ordinal // 4}-Q{ordinal % 4 + 1}"

    forecast_ok = (
        set(forecast) == {"MSFT", "GOOGL"}
        and all(
            len(company.get("interval_musd", [])) == 2
            and company["interval_musd"][0] <= company["prediction_musd"] <= company["interval_musd"][1]
            and company.get("model_prediction_musd", 0) > 0
            and company.get("prediction_source") == "growth_persistence"
            and company.get("target_quarter") == next_calendar_quarter(company.get("origin_quarter"))
            for company in forecast.values()
        )
        and ml.get("forecast", {}).get("prediction_source") == "growth_persistence"
        and "growth_persistence" in forecast_model.get("baselines", {})
        and protocol.get("target") == "yoy_log_growth"
        and protocol.get("evaluation_points") == len(ml.get("forecast", {}).get("holdout", []))
        and 0.8 <= ml.get("forecast", {}).get("calibration_coverage", 0) <= 1.0
    )
    overlap = ml.get("anomalies", {}).get("event_overlap", {})
    overlap_ok = (
        overlap.get("events") == len(ai_events)
        and 0 <= overlap.get("baseline", {}).get("observed_hits", -1) <= len(ai_events)
        and 0 <= overlap.get("comparison", {}).get("mcnemar_p", -1) <= 1
        and overlap.get("observed_hits") == sum(1 for match in overlap.get("matches", []) if match.get("matched"))
        and isinstance(overlap.get("p_value"), (int, float))
        and 0 <= overlap["p_value"] <= 1
    )
    clusters = ml.get("segment_clusters", {})
    clusters_ok = (
        clusters.get("available") is True
        and 2 <= clusters.get("k", 0) <= 4
        and len(clusters.get("assignments", [])) == clusters.get("observations")
        and 0 <= clusters.get("stability", {}).get("bootstrap_ari", -1) <= 1
    ) or (clusters.get("available") is False and bool(clusters.get("reason")))
    event_study = ml.get("event_study", {})
    study_summary = event_study.get("summary", {})
    study_windows = set(event_study.get("windows", []))
    study_placebo = event_study.get("placebo", {})
    study_independence = event_study.get("independence", {})
    study_sensitivity = event_study.get("sensitivity", {})
    study_benchmark = event_study.get("benchmark_sensitivity", {})
    event_study_ok = (
        event_study.get("available") is True
        and event_study.get("usable") is True
        and event_study.get("event_count") == len(ai_events)
        and event_study.get("usable_event_count", 0) >= 1
        and study_windows == {"-1,+1", "-5,+5", "0,+20"}
        and set(study_summary) == study_windows
        and event_study.get("estimation_window", {}).get("end") == -21
        and all(
            stats.get("n", 0) >= 1
            and isinstance(stats.get("mean"), (int, float))
            and isinstance(stats.get("ci95_low"), (int, float))
            and isinstance(stats.get("ci95_high"), (int, float))
            and stats["ci95_low"] <= stats["mean"] <= stats["ci95_high"]
            for stats in study_summary.values()
        )
        and study_placebo.get("available") is True
        and set(study_placebo.get("windows", {})) == study_windows
        and all(
            isinstance(stats.get("p_value"), (int, float))
            and isinstance(stats.get("p_value_holm"), (int, float))
            and 0 <= stats["p_value"] <= stats["p_value_holm"] <= 1
            for stats in study_placebo.get("windows", {}).values()
        )
        and study_independence.get("available") is True
        and 0
        < study_independence.get("event_count", 0)
        <= event_study.get("usable_event_count", 0)
        and study_sensitivity.get("available") is True
        and study_sensitivity.get("comparison", {}).get("verdict") in {"sensitive", "stable"}
        and study_sensitivity.get("study", {}).get("usable_event_count", 0) >= 1
        and study_benchmark.get("available") is True
        and study_benchmark.get("benchmark") in {"QQQ", "SPY"}
        and study_benchmark.get("study", {}).get("usable_event_count", 0) >= 1
        and bool(event_study.get("categories"))
        and sum(item.get("event_count", 0) for item in event_study.get("categories", []))
        == event_study.get("usable_event_count")
    )
    cards_ok = {card.get("id") for card in ml.get("model_cards", [])} == {
        "revenue_forecast",
        "investment_growth",
        "anomaly_detection",
        "segment_clustering",
    }
    ml_ok = all(
        (input_hashes_ok, forecast_ok, overlap_ok, clusters_ok, event_study_ok, cards_ok)
    )
    checks.append(
        check(
            "ml_models_contract",
            ml_ok,
            f"hashes={input_hashes_ok}, forecast={forecast_ok}, anomaly={overlap_ok}, "
            f"clusters={clusters_ok}, event_study={event_study_ok}, cards={cards_ok}",
        )
    )


    methodology = load_json(DATA_DIR / "methodology.json")
    limitations = " ".join(methodology.get("limitations", []))
    methodology_ok = len(methodology.get("formulas", {})) >= 15 and len(methodology.get("sources", [])) >= 17 and "MSFT changed" in limitations and "GOOGL revenue" in limitations and "n is small" in limitations
    checks.append(check("methodology_contract", methodology_ok, "formulas, sources, limitations"))

    tests = load_json(DATA_DIR / "tests.json")
    results = tests.get("results", [])
    codes = {result.get("bt_code") for result in results}
    statistical_ok = all(
        result.get("n") is not None
        and result.get("decision")
        and (result.get("p_value") is not None or result.get("decision") == "insufficient_data")
        for result in results
    )
    adf_ok = all(
        result.get("adf")
        for result in results
        if result.get("bt_code") in {"BT3", "BT4", "BT5"}
    )
    holm_ok = all(
        result.get("p_adj_lag_family") is not None
        and result.get("p_adj_bt_family") is not None
        and result.get("p_adjusted") is not None
        for result in results
        if result.get("bt_code") in {"BT4", "BT5"} and result.get("p_value") is not None
    )
    excluded_ok = all("excluded_quarters" in result for result in results)
    tests_ok = (
        codes == {"BT1", "BT2", "BT3", "BT4", "BT5"}
        and len(results) == 79
        and statistical_ok
        and adf_ok
        and holm_ok
        and excluded_ok
    )
    checks.append(
        check(
            "bt1_bt5_contract",
            tests_ok,
            f"{len(results)} results, codes={sorted(codes)}, adf={adf_ok}, holm={holm_ok}, excluded={excluded_ok}",
        )
    )
    bt2_ok = all(
        result.get("shapiro_p_value") is not None and result.get("test_used")
        for result in results
        if result.get("bt_code") == "BT2" and result.get("decision") != "insufficient_data"
    )
    checks.append(check("bt2_normality_rule", bt2_ok, "Shapiro-Wilk p and chosen test reported"))
    bt1 = [result for result in results if result.get("bt_code") == "BT1"]
    data_as_of = manifest.get("data_as_of") or ""
    bt1_ok = bt1_window_passed(bt1, data_as_of)
    bt1_detail = [
        f"{result.get('test_name')}: {result.get('window_start')}..{result.get('window_end')} n={result.get('n')}"
        for result in bt1
    ]
    bt1_detail.append(f"data_as_of={data_as_of or 'missing'}")
    checks.append(check("bt1_analysis_window", bt1_ok, "; ".join(bt1_detail)))
    modes = tests.get("quality_mode_comparison", [])
    quality_mode_ok = (
        tests.get("quality_mode") == "label_low"
        and tests.get("quality_mode_primary") == "B"
        and any(item.get("quality_mode") == "exclude_low" and item.get("bt_code") == "BT3" for item in modes)
        and any(item.get("quality_mode") == "exclude_low" and item.get("bt_code") == "BT4" for item in modes)
        and all(
            result.get("mode_A_n") is not None and result.get("mode_B_n") is not None
            for result in results
            if result.get("bt_code") in {"BT2", "BT3", "BT4", "BT5"}
        )
    )
    checks.append(check("stats_quality_mode_comparison", quality_mode_ok, f"{len(modes)} sensitivity rows"))
    p_display_ok = all(
        result.get("p_value_raw") is not None
        and result.get("p_value_display") is not None
        and not (isinstance(result.get("p_value"), (int, float)) and result.get("p_value") < 0.001)
        for result in results
        if result.get("p_value") is not None
    )
    checks.append(check("p_value_display_contract", p_display_ok, "raw and display p-values separated"))
    googl_capex = [
        result
        for result in results
        if result.get("bt_code") == "BT3" and "GOOGL capex_intensity" in result.get("test_name", "")
    ]
    googl_capex_ok = bool(googl_capex) and all(
        "non-stationary after first differencing" in result.get("note", "")
        or result.get("decision") == "insufficient_data"
        for result in googl_capex
    )
    checks.append(check("googl_capex_warning", googl_capex_ok, "ADF warning and effective n recorded"))

    quality = load_json(VERIFIED_DIR / "quality_report.json")
    qsummary = quality.get("summary", {})
    quality_ok = qsummary.get("quarters_expected_total") == 38 and qsummary.get("quarters_present") == 38 and qsummary.get("missing_metric_cells") == 0 and qsummary.get("verified_ratio") == 1.0 and quality.get("tag_switch") and quality.get("segment_break") and bool(quality.get("excluded_quarters")) and bool(quality.get("net_income_bridge", {}).get("companies"))
    checks.append(check("quality_contract", quality_ok, json.dumps(qsummary, ensure_ascii=False)))
    googl_exclusions = [
        item
        for item in quality.get("excluded_quarters", [])
        if item.get("ticker") == "GOOGL"
        and any(metric.get("metric") in {"capex", "cfo"} for metric in item.get("metrics", []))
    ]
    checks.append(
        check(
            "excluded_quarters_listed",
            len(googl_exclusions) >= 10,
            f"{len(googl_exclusions)} GOOGL quarters with low capex/CFO listed",
        )
    )
    bridge_quarters = {
        quarter["calendar_key"]: quarter
        for company in quality.get("net_income_bridge", {}).get("companies", [])
        if company.get("ticker") == "GOOGL"
        for quarter in company.get("quarters", [])
    }
    bridge_ok = (
        bridge_quarters.get("2026-Q1", {}).get("one_off_flag") is True
        and bridge_quarters.get("2026-Q2", {}).get("one_off_flag") is True
        and bridge_quarters.get("2026-Q1", {}).get("nonoperating_income_musd") is not None
        and bridge_quarters.get("2026-Q1", {}).get("evidence")
    )
    checks.append(
        check(
            "googl_net_income_oneoff_bridge",
            bridge_ok,
            f"2026-Q1 non-operating share={bridge_quarters.get('2026-Q1', {}).get('nonoperating_share_of_pretax')}",
        )
    )
    checks.append(check("tag_switch_recorded", any(item.get("ticker") == "GOOGL" and item.get("calendar_key") == "2025-Q2" for item in quality.get("tag_switch", [])), "GOOGL 2025-Q2"))
    ai_report = load_json(VERIFIED_DIR / "ai_events_report.json")
    verified_events = ai_report.get("events", [])
    ai_evidence_ok = (
        quality.get("restatements") is not None
        and ai_report.get("verified") == len(ai_events)
        and len(verified_events) == len(ai_events)
        and all(re.fullmatch(r"[0-9a-f]{64}", event.get("content_sha256", "")) for event in verified_events)
        and all(event.get("checks", {}).get("quote_present") for event in verified_events)
        and all(event.get("checks", {}).get("published_date_matches") for event in verified_events)
    )
    checks.append(check("ai_event_evidence", ai_evidence_ok, f"verified={ai_report.get('verified')}, rejected={ai_report.get('rejected')}"))
    ai_dates = [event.get("published_date", "") for event in verified_events]
    ai_coverage_ok = (
        bool(ai_dates)
        and max(ai_dates) >= "2026-06-01"
        and all(
            any(
                event.get("ticker") == ticker
                and event.get("published_date", "") >= "2024-06-01"
                for event in verified_events
            )
            for ticker in ("MSFT", "GOOGL")
        )
    )
    checks.append(
        check(
            "ai_event_coverage_2024_06_to_2026_q3",
            ai_coverage_ok,
            f"events={len(verified_events)}, range={min(ai_dates) if ai_dates else None}..{max(ai_dates) if ai_dates else None}",
        )
    )

    link = load_json(VERIFIED_DIR / "link_report.json")
    link_ok = (
        link.get("summary", {}).get("total", 0) >= 84
        and link.get("summary", {}).get("broken") == 0
        and link.get("summary", {}).get("ok", 0) > 0
    )
    negative = {item.get("id"): item.get("result") for item in link.get("negative_checks", [])}
    checks.append(check("link_report_contract", link_ok, json.dumps(link.get("summary", {}), ensure_ascii=False)))
    checks.append(check("negative_controls", negative_controls_passed(negative), str(negative)))

    reconcile = load_json(VERIFIED_DIR / "reconcile_report.json")
    rsummary = reconcile.get("summary", {})
    rchecks = reconcile.get("checks", [])
    q4 = [item for item in rchecks if item.get("check") == "q4_residual"]
    reconcile_ok = rsummary.get("fail") == 0 and len(q4) == 8 and all(item.get("status") == "ok" and item.get("residual", 1) <= 0.005 for item in q4)
    checks.append(check("reconcile_contract", reconcile_ok, json.dumps(rsummary, ensure_ascii=False)))

    secondary_checks = [item for item in rchecks if item.get("check") == "secondary_close"]
    secondary_ok = (
        len(secondary_checks) == 4
        and all(item.get("status") == "ok" for item in secondary_checks)
        and all(item.get("compared_days", 0) >= 30 for item in secondary_checks)
        and all(item.get("max_relative_difference", 1) <= 0.001 for item in secondary_checks)
        and all(item.get("response_sha256") for item in secondary_checks)
    )
    checks.append(check("secondary_close_contract", secondary_ok, "; ".join(f"{item.get('ticker')}={item.get('status')}" for item in secondary_checks)))

    adjusted_checks = [item for item in rchecks if item.get("check") == "secondary_adjusted_close"]
    adjusted_ok = adjusted_close_contract_passed(
        adjusted_checks,
        os.environ.get("TIINGO_API_KEY", ""),
    )
    checks.append(check("adjusted_close_contract", adjusted_ok, "; ".join(f"{item.get('ticker')}={item.get('status')}" for item in adjusted_checks)))
    selfchecks = [item for item in rchecks if item.get("check") == "adjusted_close_selfcheck"]
    selfcheck_ok = (
        len(selfchecks) == 2
        and all(item.get("status") == "ok" for item in selfchecks)
        and all(item.get("max_relative_difference", 1) <= 0.001 for item in selfchecks)
        and all(item.get("split_continuity_ok") is True for item in selfchecks)
    )
    checks.append(
        check(
            "adjusted_close_selfcheck_contract",
            selfcheck_ok,
            "; ".join(
                f"{item.get('ticker')}=max {item.get('max_relative_difference'):.6%}"
                for item in selfchecks
                if item.get("max_relative_difference") is not None
            ),
        )
    )
    allowlist = yaml.safe_load((ROOT / "config" / "allowlist.yaml").read_text(encoding="utf-8"))
    allowlist_ok = {"api.nasdaq.com", "blog.google", "api.tiingo.com"}.issubset(
        set(allowlist.get("allowed_domains", []))
    )
    checks.append(
        check(
            "approved_allowlist_domains",
            allowlist_ok,
            f"{len(allowlist.get('allowed_domains', []))} domains, CR-13 additions approved",
        )
    )

    facts_path = RAW_DIR / "sec" / "facts.csv"
    facts_traceable = False
    if facts_path.exists():
        import csv

        with facts_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
        facts_traceable = bool(rows) and all(
            row.get("source_url")
            and row.get("accession_number")
            and row.get("fetched_at")
            and row.get("response_sha256")
            and (
                row.get("is_original", "").lower() != "true"
                or row.get("verified", "").lower() == "true"
            )
            for row in rows
        )
    checks.append(check("raw_facts_traceability", facts_traceable, "source/accession/hash on every row; original facts verified"))

    run_id = manifest.get("run_id")
    run_manifest_path = RAW_DIR / "runs" / str(run_id) / "manifest.json" if run_id else None
    sync_log_path = VERIFIED_DIR / "sync_log.jsonl"
    audit_trail_ok = bool(run_manifest_path and run_manifest_path.exists() and sync_log_path.exists())
    audit_detail = []
    if audit_trail_ok:
        run_manifest = load_json(run_manifest_path)
        archived_files_ok = True
        for item in run_manifest.get("files", []):
            archived_path = RAW_DIR / item.get("path", "")
            if not archived_path.exists() or sha256_bytes(archived_path.read_bytes()) != item.get("sha256"):
                archived_files_ok = False
                audit_detail.append(f"archive:{item.get('path')}")
        sync_rows = [
            json.loads(line)
            for line in sync_log_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        run_sync_rows = [item for item in sync_rows if item.get("run_id") == run_id]
        sync_ok = bool(run_sync_rows) and all(
            item.get("started_at") and item.get("finished_at") and item.get("source")
            and item.get("status") in {"success", "partial"}
            and isinstance(item.get("records_added"), int)
            for item in run_sync_rows
        )
        audit_trail_ok = run_manifest.get("run_id") == run_id and archived_files_ok and sync_ok
        if not archived_files_ok:
            audit_detail.append("archived raw file checksum mismatch")
        if not sync_ok:
            audit_detail.append("missing or failed source sync records")
    checks.append(
        check(
            "run_audit_trail",
            audit_trail_ok,
            "; ".join(audit_detail) if audit_detail else f"run_id={run_id}",
        )
    )

    cache_index = RAW_DIR / "_cache" / "_index.jsonl"
    cache_ok = cache_index.exists() and cache_index.read_text(encoding="utf-8").count("\n") >= 10
    checks.append(check("response_cache_present", cache_ok, str(cache_index)))

    actions_path = RAW_DIR / "prices" / "corporate_actions.csv"
    actions_ok = False
    if actions_path.exists():
        import csv

        with actions_path.open("r", encoding="utf-8", newline="") as handle:
            actions = list(csv.DictReader(handle))
        actions_ok = any(row.get("ticker") == "GOOGL" and row.get("action_date") == "2022-07-18" and row.get("action_type") == "split" and abs(float(row.get("value", 0)) - 20.0) < 1e-9 for row in actions)
    checks.append(check("googl_split_2022_07_18", actions_ok, "20:1 split recorded"))

    db_ok, db_detail = check_sqlite_handoff(DB_PATH, manifest)
    checks.append(check("sqlite_handoff", db_ok, db_detail))

    total_bytes = sum(path.stat().st_size for path in DATA_DIR.rglob("*.json"))
    checks.append(check("web_data_size_under_5mb", total_bytes <= 5 * 1024 * 1024, f"{total_bytes} bytes"))

    max_price_date = max(
        load_json(DATA_DIR / "prices" / f"{ticker}.json")["rows"][-1]["date"]
        for ticker in ("MSFT", "GOOGL", "SPY", "QQQ")
    )
    checks.append(check("no_future_market_data", max_price_date <= manifest.get("data_as_of", ""), f"max_price_date={max_price_date}, data_as_of={manifest.get('data_as_of')}"))

    return checks


def acceptance_report_markdown(
    *,
    overall: str,
    source_summary: dict[str, Any] | None,
    contract_summary: dict[str, Any],
    samples: list[dict[str, Any]],
    checks: list[dict[str, Any]],
) -> str:
    """Render the failing samples and contracts as a compact Markdown report."""
    lines = [f"## Acceptance check: {overall}", ""]
    if source_summary is not None:
        lines.append(
            f"- source samples: {source_summary['matched']}/{source_summary['total']} "
            f"matched (seed {source_summary['seed']})"
        )
    lines.append(
        f"- contract checks: {contract_summary['passed']}/{contract_summary['total']} passed"
    )

    failed_samples = [item for item in samples if item.get("result") != "ok"]
    lines += ["", f"### Failed source samples ({len(failed_samples)})"]
    if failed_samples:
        for item in failed_samples:
            lines.append(
                f"- `{item.get('id')}` {item.get('type')} {item.get('ticker')} "
                f"{item.get('metric')}: {item.get('reason') or 'no reason recorded'}"
            )
    else:
        lines.append("- none")

    failed_checks = [item for item in checks if item.get("result") != "ok"]
    lines += ["", f"### Failed contract checks ({len(failed_checks)})"]
    if failed_checks:
        for item in failed_checks:
            lines.append(f"- `{item['name']}`: {item.get('detail') or 'no detail recorded'}")
    else:
        lines.append("- none")
    return "\n".join(lines) + "\n"


def write_report(path: Path | None, text: str) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _display_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def handoff_provenance(db_path: Path) -> tuple[Any, Any, Any] | None:
    """Return the run provenance stored in the handoff DB, or None if unreadable."""
    try:
        connection = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    except sqlite3.Error:
        return None
    try:
        rows = connection.execute(
            "SELECT run_id, snapshot_version, data_as_of FROM handoff_metadata"
        ).fetchall()
    except sqlite3.Error:
        return None
    finally:
        connection.close()
    return rows[0] if len(rows) == 1 else None


def environment_blockers() -> dict[str, str]:
    """Name the contract failures that only this machine's inputs can cause.

    The contract conditions are unchanged. Each entry points at an input that is
    not committed to the repository, so ``--contracts-only`` can separate a
    machine missing that input from a real regression in the data pipeline.
    """
    blockers: dict[str, str] = {}
    if not os.environ.get("TIINGO_API_KEY", "").strip():
        blockers["adjusted_close_contract"] = (
            "TIINGO_API_KEY is not set, so the four adjusted-close rows cannot be "
            "cross-checked against Tiingo and stay 'unverified'"
        )

    manifest: dict[str, Any] = {}
    manifest_path = DATA_DIR / "manifest.json"
    if manifest_path.exists():
        try:
            manifest = load_json(manifest_path)
        except (OSError, ValueError):
            manifest = {}
    run_id = manifest.get("run_id")
    run_dir = RAW_DIR / "runs" / str(run_id) if run_id else RAW_DIR / "runs"
    if not run_dir.is_dir():
        blockers["run_audit_trail"] = (
            f"no crawl archive at {_display_path(run_dir)}; "
            f"{_display_path(RAW_DIR / 'runs')} is gitignored and a local crawl creates it"
        )

    if not DB_PATH.exists():
        blockers["sqlite_handoff"] = (
            f"{_display_path(DB_PATH)} is missing; {_display_path(DB_PATH.parent)} is "
            "gitignored and a local pipeline run creates the handoff database"
        )
    else:
        provenance = handoff_provenance(DB_PATH)
        expected = (
            manifest.get("run_id"),
            manifest.get("snapshot_version"),
            manifest.get("data_as_of"),
        )
        if provenance is not None and provenance != expected:
            blockers["sqlite_handoff"] = (
                f"{_display_path(DB_PATH)} was built by run {provenance[0]} "
                f"(snapshot {provenance[1]}, {provenance[2]}), not the committed run "
                f"{expected[0]} (snapshot {expected[1]}); "
                f"{_display_path(DB_PATH.parent)} is gitignored, so only a local "
                "pipeline run replaces it"
            )
    return blockers


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify AICOR acceptance contracts and live samples."
    )
    parser.add_argument(
        "--contracts-only",
        action="store_true",
        help=(
            "run only the offline contract checks; skips the live SEC/Yahoo "
            "samples, needs no SEC_USER_AGENT, and writes no evidence file"
        ),
    )
    parser.add_argument(
        "--report",
        type=Path,
        metavar="PATH",
        help=(
            "write a Markdown report naming every failing sample and contract "
            "with its reason (used by CI without access to the job log)"
        ),
    )
    return parser.parse_args(argv)


def contracts_only_main(report_path: Path | None = None) -> int:
    """Run the offline contract checks without live samples or evidence output."""
    for directory in (DATA_DIR, VERIFIED_DIR, RAW_DIR):
        if not directory.exists():
            print(f"Missing required directory: {directory}", file=sys.stderr)
            return 2

    try:
        checks = contract_checks()
    except Exception as error:  # noqa: BLE001 - local reproduction must explain, not crash
        detail = f"{type(error).__name__}: {error}"
        print(f"Contract checks could not run: {detail}", file=sys.stderr)
        write_report(
            report_path,
            f"## Acceptance check: ERROR\n\n- contract checks could not run: `{detail}`\n",
        )
        return 2

    failed_checks = [item for item in checks if item["result"] != "ok"]
    blockers = environment_blockers()
    environment_failures: list[dict[str, Any]] = []
    regressions: list[dict[str, Any]] = []
    for item in failed_checks:
        reason = blockers.get(item["name"])
        if reason is None:
            regressions.append(item)
            continue
        item["environment_dependency"] = reason
        environment_failures.append(item)

    contract_summary = {
        "total": len(checks),
        "passed": len(checks) - len(failed_checks),
        "failed": len(failed_checks),
        "failed_environment_dependency": len(environment_failures),
        "failed_regression": len(regressions),
        "passed_all": not failed_checks,
    }
    overall = "PASS" if not failed_checks else "FAIL"
    print()
    print(
        json.dumps(
            {
                "mode": "contracts-only",
                "source_checks": {"skipped": "contracts-only mode needs no SEC_USER_AGENT"},
                "contract_checks": contract_summary,
                "environment_dependencies": blockers,
                "overall": overall,
                "evidence": "not written (contracts-only mode)",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if environment_failures:
        print(
            "\nFailed contract checks caused by this machine's missing local inputs "
            "(not a regression; the contract conditions are unchanged):"
        )
        for item in environment_failures:
            print(f"- {item['name']}: {item['detail']}")
            print(f"  environment: {item['environment_dependency']}")
    if regressions:
        print("\nFailed contract checks that need investigation (regression):")
        for item in regressions:
            print(f"- {item['name']}: {item['detail']}")
    write_report(
        report_path,
        acceptance_report_markdown(
            overall=overall,
            source_summary=None,
            contract_summary=contract_summary,
            samples=[],
            checks=checks,
        ),
    )
    return 0 if overall == "PASS" else 1


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.contracts_only:
        return contracts_only_main(args.report)
    if not os.environ.get("SEC_USER_AGENT", "").strip():
        print(
            "SEC_USER_AGENT is not configured; live SEC/Yahoo source checks cannot run. "
            "Set it to a project name plus a real contact address, then rerun.",
            file=sys.stderr,
        )
        return 2
    for directory in (DATA_DIR, VERIFIED_DIR, RAW_DIR, EVIDENCE_DIR):
        if not directory.exists():
            print(f"Missing required directory: {directory}", file=sys.stderr)
            return 2

    financials = load_json(DATA_DIR / "financials.json")
    rng = random.Random(SEED)
    samples = draw_samples(financials, rng)
    verified_samples: list[dict[str, Any]] = []
    for index, sample in enumerate(samples, start=1):
        sample_id = f"V{index:02d}"
        try:
            if sample["type"] == "financial":
                result = verify_financial(sample)
            elif sample["type"] == "segment":
                result = verify_segment(sample)
            else:
                result = verify_price(sample)
        except Exception as exc:  # noqa: BLE001 - acceptance must record, not crash
            result = {**sample, "result": "fail", "reason": f"{type(exc).__name__}: {exc}"}
        result["id"] = sample_id
        verified_samples.append(result)
        print(f"{sample_id} {result['type']:<9} {result['ticker']:<5} {result.get('metric', ''):<18} {result['result']:<4} {result.get('reason', '')}")

    matched = sum(1 for item in verified_samples if item["result"] == "ok")
    source_summary = {
        "total": len(verified_samples),
        "matched": matched,
        "failed": len(verified_samples) - matched,
        "passed": matched == len(verified_samples) == 10,
        "seed": SEED,
        "selection": "2 core financial + 1 EPS per company, 1 segment per company, 1 price per company",
    }

    try:
        checks = contract_checks()
    except Exception as error:  # noqa: BLE001 - CI needs the failing check, not a traceback
        checks = [
            check("contract_checks_crashed", False, f"{type(error).__name__}: {error}")
        ]
    failed_checks = [item for item in checks if item["result"] != "ok"]
    contract_summary = {
        "total": len(checks),
        "passed": len(checks) - len(failed_checks),
        "failed": len(failed_checks),
        "passed_all": not failed_checks,
    }

    overall = "PASS" if source_summary["passed"] and contract_summary["passed_all"] else "FAIL"
    evidence = {
        "schema_version": "1.0",
        "checked_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "snapshot_version": load_json(DATA_DIR / "manifest.json").get("snapshot_version"),
        "data_as_of": load_json(DATA_DIR / "manifest.json").get("data_as_of"),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "sec_user_agent_configured": bool(os.environ.get("SEC_USER_AGENT", "").strip()),
        },
        "source_checks": source_summary,
        "samples": verified_samples,
        "contract_checks": contract_summary,
        "checks": checks,
        "overall": overall,
    }
    output_path = EVIDENCE_DIR / f"acceptance_{load_json(DATA_DIR / 'manifest.json').get('data_as_of')}.json"
    write_json(output_path, evidence)

    print()
    print(json.dumps({"source_checks": source_summary, "contract_checks": contract_summary, "overall": overall, "evidence": str(output_path)}, ensure_ascii=False, indent=2))
    if failed_checks:
        print("\nFailed contract checks:")
        for item in failed_checks:
            print(f"- {item['name']}: {item['detail']}")
    write_report(
        args.report,
        acceptance_report_markdown(
            overall=overall,
            source_summary=source_summary,
            contract_summary=contract_summary,
            samples=verified_samples,
            checks=checks,
        ),
    )
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
