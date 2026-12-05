import json
import sqlite3
from datetime import date

import pytest

from scripts import acceptance_check
from scripts.acceptance_check import (
    adjusted_close_contract_passed,
    bt1_window_passed,
    negative_controls_passed,
    check_sqlite_handoff,
    latest_completed_price_row,
    main,
    manifest_checksum,
    parse_args,
    sha256_bytes,
)


def test_adjusted_close_contract_requires_tiingo_provenance_for_all_tickers():
    checks = [
        {
            "ticker": ticker,
            "status": "ok",
            "response_sha256": f"{index:064x}",
        }
        for index, ticker in enumerate(("MSFT", "GOOGL", "SPY", "QQQ"), start=1)
    ]

    assert adjusted_close_contract_passed(checks, "tiingo-key")
    assert not adjusted_close_contract_passed(checks[:-1], "tiingo-key")
    assert not adjusted_close_contract_passed(
        [{**checks[-1], "response_sha256": ""}, *checks[:-1]], "tiingo-key"
    )


def test_adjusted_close_contract_allows_unverified_only_without_tiingo_key():
    checks = [
        {"ticker": ticker, "status": "unverified"}
        for ticker in ("MSFT", "GOOGL", "SPY", "QQQ")
    ]

    assert adjusted_close_contract_passed(checks, "")
    assert not adjusted_close_contract_passed(checks[:-1], "")


def test_latest_completed_price_row_skips_the_current_incomplete_session():
    rows = [
        {"date": "2026-11-03", "close": 100.0},
        {"date": "2026-11-04", "close": 101.0},
        {"date": "2026-11-05", "close": 102.0},
    ]

    assert latest_completed_price_row(rows, today=date(2026, 11, 5)) == rows[1]


def test_latest_completed_price_row_fails_without_a_completed_session():
    with pytest.raises(ValueError, match="no completed trading date"):
        latest_completed_price_row(
            [{"date": "2026-11-05", "close": 102.0}], today=date(2026, 11, 5)
        )


def test_manifest_checksum_normalizes_windows_json_line_endings(tmp_path):
    path = tmp_path / "dashboard.json"
    canonical = b'{\n  "snapshot_version": "v1"\n}\n'
    path.write_bytes(canonical.replace(b"\n", b"\r\n"))

    assert manifest_checksum(path) == "sha256:" + sha256_bytes(canonical)


def test_contracts_only_flag_is_opt_in():
    assert parse_args([]).contracts_only is False
    assert parse_args(["--contracts-only"]).contracts_only is True


def test_contracts_only_mode_runs_without_sec_user_agent(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setattr(
        acceptance_check,
        "contract_checks",
        lambda: [{"name": "dashboard_files", "result": "ok", "detail": "all present"}],
    )
    evidence_dir = tmp_path / "evidence"
    monkeypatch.setattr(acceptance_check, "EVIDENCE_DIR", evidence_dir)

    assert main(["--contracts-only"]) == 0

    summary = json.loads(capsys.readouterr().out)
    assert summary["mode"] == "contracts-only"
    assert summary["source_checks"] == {
        "skipped": "contracts-only mode needs no SEC_USER_AGENT"
    }
    assert summary["contract_checks"] == {
        "total": 1,
        "passed": 1,
        "failed": 0,
        "failed_environment_dependency": 0,
        "failed_regression": 0,
        "passed_all": True,
    }
    assert summary["overall"] == "PASS"
    assert summary["evidence"] == "not written (contracts-only mode)"
    assert not evidence_dir.exists()


def test_contracts_only_mode_reports_failed_checks_and_exits_nonzero(
    monkeypatch, capsys
):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setattr(
        acceptance_check,
        "contract_checks",
        lambda: [
            {"name": "dashboard_files", "result": "ok", "detail": "all present"},
            {"name": "sqlite_handoff", "result": "fail", "detail": "database is missing"},
        ],
    )
    monkeypatch.setattr(acceptance_check, "environment_blockers", lambda: {})

    assert main(["--contracts-only"]) == 1

    stdout = capsys.readouterr().out
    summary_text, _, failures = stdout.partition(
        "Failed contract checks that need investigation (regression):"
    )
    summary = json.loads(summary_text.strip())
    assert summary["contract_checks"]["failed"] == 1
    assert summary["contract_checks"]["failed_regression"] == 1
    assert summary["contract_checks"]["failed_environment_dependency"] == 0
    assert summary["overall"] == "FAIL"
    assert "- sqlite_handoff: database is missing" in failures


def test_contracts_only_mode_separates_environment_failures_from_regressions(
    monkeypatch, capsys
):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setattr(
        acceptance_check,
        "contract_checks",
        lambda: [
            {"name": "sqlite_handoff", "result": "fail", "detail": "database is missing"},
            {
                "name": "p_value_display_contract",
                "result": "fail",
                "detail": "raw and display p-values merged",
            },
        ],
    )
    monkeypatch.setattr(
        acceptance_check,
        "environment_blockers",
        lambda: {"sqlite_handoff": "data/db/aicor.sqlite is missing"},
    )

    assert main(["--contracts-only"]) == 1

    stdout = capsys.readouterr().out
    summary = json.loads(
        stdout.partition("Failed contract checks caused by")[0].strip()
    )
    assert summary["contract_checks"]["failed"] == 2
    assert summary["contract_checks"]["failed_environment_dependency"] == 1
    assert summary["contract_checks"]["failed_regression"] == 1
    assert summary["environment_dependencies"] == {
        "sqlite_handoff": "data/db/aicor.sqlite is missing"
    }
    environment_section, _, regression_section = stdout.partition(
        "Failed contract checks that need investigation (regression):"
    )
    assert "- sqlite_handoff: database is missing" in environment_section
    assert "environment: data/db/aicor.sqlite is missing" in environment_section
    assert "p_value_display_contract" not in environment_section
    assert "- p_value_display_contract: raw and display p-values merged" in regression_section


def test_environment_blockers_name_the_missing_local_inputs(tmp_path, monkeypatch):
    monkeypatch.delenv("TIINGO_API_KEY", raising=False)
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "manifest.json").write_text('{"run_id": "run_local"}\n', encoding="utf-8")
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    db_path = tmp_path / "db" / "aicor.sqlite"
    monkeypatch.setattr(acceptance_check, "DATA_DIR", data_dir)
    monkeypatch.setattr(acceptance_check, "RAW_DIR", raw_dir)
    monkeypatch.setattr(acceptance_check, "DB_PATH", db_path)

    blockers = acceptance_check.environment_blockers()

    assert set(blockers) == {
        "adjusted_close_contract",
        "run_audit_trail",
        "sqlite_handoff",
    }
    assert "TIINGO_API_KEY" in blockers["adjusted_close_contract"]
    assert "run_local" in blockers["run_audit_trail"]
    assert "aicor.sqlite" in blockers["sqlite_handoff"]

    monkeypatch.setenv("TIINGO_API_KEY", "tiingo-key")
    (raw_dir / "runs" / "run_local").mkdir(parents=True)
    db_path.parent.mkdir(parents=True)
    db_path.write_bytes(b"")

    assert acceptance_check.environment_blockers() == {}


def test_environment_blockers_flag_a_stale_local_handoff_database(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("TIINGO_API_KEY", "tiingo-key")
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "manifest.json").write_text(
        json.dumps(
            {
                "run_id": "run_current",
                "snapshot_version": "v20261127.19",
                "data_as_of": "2026-11-27",
            }
        ),
        encoding="utf-8",
    )
    raw_dir = tmp_path / "raw"
    (raw_dir / "runs" / "run_current").mkdir(parents=True)
    db_path = tmp_path / "db" / "aicor.sqlite"
    db_path.parent.mkdir()
    monkeypatch.setattr(acceptance_check, "DATA_DIR", data_dir)
    monkeypatch.setattr(acceptance_check, "RAW_DIR", raw_dir)
    monkeypatch.setattr(acceptance_check, "DB_PATH", db_path)

    def write_provenance(run_id: str, snapshot_version: str, data_as_of: str) -> None:
        if db_path.exists():
            db_path.unlink()
        connection = sqlite3.connect(db_path)
        try:
            connection.execute(
                "CREATE TABLE handoff_metadata "
                "(run_id TEXT, snapshot_version TEXT, data_as_of TEXT)"
            )
            connection.execute(
                "INSERT INTO handoff_metadata VALUES (?, ?, ?)",
                (run_id, snapshot_version, data_as_of),
            )
            connection.commit()
        finally:
            connection.close()

    write_provenance("run_previous", "v20261106.9", "2026-11-06")

    blockers = acceptance_check.environment_blockers()

    assert set(blockers) == {"sqlite_handoff"}
    assert "run_previous" in blockers["sqlite_handoff"]
    assert "run_current" in blockers["sqlite_handoff"]

    # Same run as the manifest: a row-count mismatch is then a real regression.
    write_provenance("run_current", "v20261127.19", "2026-11-27")

    assert acceptance_check.environment_blockers() == {}


def test_contracts_only_mode_leaves_existing_evidence_untouched(
    tmp_path, monkeypatch
):
    evidence_dir = tmp_path / "evidence"
    evidence_dir.mkdir()
    evidence_file = evidence_dir / "acceptance_2026-11-27.json"
    evidence_file.write_text('{"overall": "PASS"}\n', encoding="utf-8")
    monkeypatch.setattr(acceptance_check, "EVIDENCE_DIR", evidence_dir)
    monkeypatch.setattr(acceptance_check, "contract_checks", lambda: [])

    assert main(["--contracts-only"]) == 0

    assert [path.name for path in evidence_dir.iterdir()] == [evidence_file.name]
    assert evidence_file.read_text(encoding="utf-8") == '{"overall": "PASS"}\n'


def test_contracts_only_mode_reports_missing_data_directory(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(acceptance_check, "DATA_DIR", tmp_path / "missing")

    assert main(["--contracts-only"]) == 2
    assert "Missing required directory" in capsys.readouterr().err


def test_contracts_only_mode_reports_unreadable_dashboard_data(
    tmp_path, monkeypatch, capsys
):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    verified_dir = tmp_path / "verified"
    verified_dir.mkdir()
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    monkeypatch.setattr(acceptance_check, "DATA_DIR", data_dir)
    monkeypatch.setattr(acceptance_check, "VERIFIED_DIR", verified_dir)
    monkeypatch.setattr(acceptance_check, "RAW_DIR", raw_dir)
    # contract_checks() requires manifest.json; without it the gate must explain
    # instead of raising a traceback, and must exit with the setup-error code.

    assert main(["--contracts-only"]) == 2
    assert "Contract checks could not run" in capsys.readouterr().err


def test_full_mode_still_requires_sec_user_agent(monkeypatch, capsys):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)

    assert main([]) == 2
    assert "SEC_USER_AGENT is not configured" in capsys.readouterr().err


def test_sqlite_handoff_requires_manifest_metadata_match(tmp_path):
    database_path = tmp_path / "aicor.sqlite"
    manifest = {
        "schema_version": "1.0",
        "run_id": "run_current",
        "snapshot_version": "v20261107.1",
        "data_as_of": "2026-11-07",
        "generated_at": "2026-11-07T10:00:00Z",
        "row_counts": {
            "facts": 1,
            "filings": 1,
            "segments": 1,
            "financial_quarters": 38,
            "prices": 1,
        },
    }
    with sqlite3.connect(database_path) as connection:
        for table in ("facts", "filings", "segments", "company_financials", "prices"):
            connection.execute(f"CREATE TABLE {table} (value TEXT)")
            connection.execute(f"INSERT INTO {table} VALUES ('row')")
        connection.executemany(
            "INSERT INTO company_financials VALUES (?)",
            [("row",)] * 37,
        )
        connection.execute(
            "CREATE TABLE handoff_metadata (schema_version TEXT, run_id TEXT, "
            "snapshot_version TEXT, data_as_of TEXT, generated_at TEXT)"
        )
        connection.execute(
            "INSERT INTO handoff_metadata VALUES "
            "('1.0', 'run_previous', 'v20261107.1', '2026-11-07', '2026-11-07T10:00:00Z')"
        )

    passed, detail = check_sqlite_handoff(database_path, manifest)

    assert not passed
    assert "run_id" in detail

    with sqlite3.connect(database_path) as connection:
        connection.execute("DELETE FROM handoff_metadata")
        connection.execute(
            "INSERT INTO handoff_metadata VALUES "
            "('1.0', 'run_current', 'v20261107.1', '2026-11-07', '2026-11-07T10:00:00Z')"
        )

    passed, detail = check_sqlite_handoff(database_path, manifest)

    assert passed
    assert "run_current" in detail


def test_acceptance_report_lists_failed_samples_and_contracts():
    report = acceptance_check.acceptance_report_markdown(
        overall="FAIL",
        source_summary={
            "total": 10,
            "matched": 9,
            "failed": 1,
            "passed": False,
            "seed": 20261104,
        },
        contract_summary={"total": 2, "passed": 1, "failed": 1, "passed_all": False},
        samples=[
            {
                "id": "V01",
                "type": "financial",
                "ticker": "MSFT",
                "metric": "revenue",
                "result": "ok",
                "reason": "",
            },
            {
                "id": "V09",
                "type": "price",
                "ticker": "MSFT",
                "metric": "close",
                "result": "fail",
                "reason": "price date not found in Yahoo chart",
            },
        ],
        checks=[
            {"name": "dashboard_files", "result": "ok", "detail": "all present"},
            {
                "name": "adjusted_close_contract",
                "result": "fail",
                "detail": "MSFT=unverified",
            },
        ],
    )

    assert report.startswith("## Acceptance check: FAIL")
    assert "- source samples: 9/10 matched (seed 20261104)" in report
    assert "### Failed source samples (1)" in report
    assert "- `V09` price MSFT close: price date not found in Yahoo chart" in report
    assert "V01" not in report
    assert "### Failed contract checks (1)" in report
    assert "- `adjusted_close_contract`: MSFT=unverified" in report


def test_contracts_only_mode_writes_the_report_file(tmp_path, monkeypatch):
    monkeypatch.setattr(
        acceptance_check,
        "contract_checks",
        lambda: [
            {"name": "sqlite_handoff", "result": "fail", "detail": "database is missing"}
        ],
    )
    monkeypatch.setattr(acceptance_check, "environment_blockers", lambda: {})
    report_path = tmp_path / "nested" / "acceptance-report.md"

    assert main(["--contracts-only", "--report", str(report_path)]) == 1

    text = report_path.read_text(encoding="utf-8")
    assert text.startswith("## Acceptance check: FAIL")
    assert "- `sqlite_handoff`: database is missing" in text


def test_contracts_only_mode_reports_a_crash_in_the_report_file(tmp_path, monkeypatch):
    def explode():
        raise FileNotFoundError("manifest.json")

    monkeypatch.setattr(acceptance_check, "contract_checks", explode)
    report_path = tmp_path / "acceptance-report.md"

    assert main(["--contracts-only", "--report", str(report_path)]) == 2

    text = report_path.read_text(encoding="utf-8")
    assert text.startswith("## Acceptance check: ERROR")
    assert "FileNotFoundError: manifest.json" in text


def test_ml_contract_covers_event_study_sensitivity_and_ci():
    checks = {check["name"]: check for check in acceptance_check.contract_checks()}
    ml_check = checks["ml_models_contract"]
    assert ml_check["result"] == "ok"
    assert "event_study=True" in ml_check["detail"]


def test_negative_controls_only_relax_the_drifting_r2_probe():
    """R1/R3 keep their exact taxonomy; only R2 accepts "blocked" (SEC 403)."""
    assert negative_controls_passed({"R1": "blocked", "R2": "broken", "R3": "soft404"})
    assert negative_controls_passed({"R1": "blocked", "R2": "blocked", "R3": "soft404"})

    # A reachable probe stops testing anything, so it must fail the gate.
    assert not negative_controls_passed({"R1": "blocked", "R2": "ok", "R3": "soft404"})
    assert not negative_controls_passed({"R1": "blocked", "R2": "low", "R3": "soft404"})

    # R1 must stay a JavaScript-challenge refusal, R3 a soft-404.
    assert not negative_controls_passed({"R1": "broken", "R2": "broken", "R3": "soft404"})
    assert not negative_controls_passed({"R1": "soft404", "R2": "broken", "R3": "soft404"})
    assert not negative_controls_passed({"R1": "ok", "R2": "broken", "R3": "soft404"})
    assert not negative_controls_passed({"R1": "blocked", "R2": "broken", "R3": "blocked"})
    assert not negative_controls_passed({"R1": "blocked", "R2": "broken", "R3": "broken"})
    assert not negative_controls_passed({"R1": "blocked", "R2": "broken", "R3": "ok"})
    assert not negative_controls_passed({})


def make_bt1_row(start: str, end: str, *, n: int = 59) -> dict:
    return {
        "bt_code": "BT1",
        "test_name": "MSFT monthly excess return vs SPY",
        "window_start": start,
        "window_end": end,
        "n": n,
    }


def test_bt1_window_accepts_a_window_ending_after_the_old_frozen_bound():
    """The crawl on 2026-12-01 produced 2026-11-30 and the frozen 2026-10-31 failed."""
    rows = [
        make_bt1_row("2022-01-31", "2026-11-30"),
        make_bt1_row("2022-01-31", "2026-11-30"),
    ]

    assert bt1_window_passed(rows, "2026-12-01")
    assert bt1_window_passed(rows, "2026-11-30")


def test_bt1_window_fails_when_window_end_is_after_data_as_of():
    rows = [
        make_bt1_row("2022-01-31", "2026-11-30"),
        make_bt1_row("2022-01-31", "2026-11-30"),
    ]

    assert not bt1_window_passed(rows, "2026-11-27")
    assert not bt1_window_passed(rows, "2026-11-29")


def test_bt1_window_fails_without_the_inputs_it_needs():
    rows = [
        make_bt1_row("2022-01-31", "2026-11-30"),
        make_bt1_row("2022-01-31", "2026-11-30"),
    ]

    assert not bt1_window_passed(rows, "")
    assert not bt1_window_passed(rows[:1], "2026-12-01")
    assert not bt1_window_passed([{**rows[0], "window_end": ""}, rows[1]], "2026-12-01")
    assert not bt1_window_passed([{**rows[0], "window_start": ""}, rows[1]], "2026-12-01")
    assert not bt1_window_passed(
        [make_bt1_row("2021-12-31", "2026-11-30"), rows[1]], "2026-12-01"
    )
    assert not bt1_window_passed(
        [make_bt1_row("2022-01-31", "2026-11-30", n=29), rows[1]], "2026-12-01"
    )
