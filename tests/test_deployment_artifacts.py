"""Checked-in deployment artifacts are complete enough for an operator."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_compose_keeps_data_and_logs_and_binds_loopback():
    document = yaml.safe_load(
        (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    )
    backend = document["services"]["backend"]

    assert backend["ports"] == ["127.0.0.1:8000:8000"]
    assert backend["env_file"] == [".env"]
    assert backend["healthcheck"]["test"][0] == "CMD"
    assert backend["restart"] == "unless-stopped"
    assert "aicor-snapshot:/app/web/public/data" in backend["volumes"]
    assert "aicor-pipeline-data:/app/data" in backend["volumes"]
    assert "aicor-logs:/app/logs" in backend["volumes"]
    assert set(document["volumes"]) >= {
        "aicor-snapshot",
        "aicor-pipeline-data",
        "aicor-logs",
    }


def test_nginx_proxies_sse_without_buffering_and_terminates_tls():
    text = (ROOT / "deploy" / "nginx.conf").read_text(encoding="utf-8")

    for token in (
        "ssl_certificate",
        "location = /api/events",
        "proxy_buffering off",
        "proxy_cache off",
        "proxy_read_timeout 1h",
        "limit_req_zone",
        "gzip on",
        "return 301 https://",
    ):
        assert token in text
    # SSE must never be gzipped by the proxy.
    assert "text/event-stream" not in text.split("gzip_types", 1)[1].split(";", 1)[0]


def test_caddy_proxies_sse_without_buffering():
    text = (ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")

    for token in (
        "aicor.example.com",
        "encode gzip",
        "path /api/events",
        "flush_interval -1",
        "reverse_proxy 127.0.0.1:8000",
        "Strict-Transport-Security",
    ):
        assert token in text


def test_deploy_readme_lists_operator_inputs_and_smoke_tests():
    text = (ROOT / "deploy" / "README.md").read_text(encoding="utf-8")

    for token in (
        "CRON_SECRET",
        "AICOR_ALLOWED_ORIGINS",
        "SEC_USER_AGENT",
        "GITHUB_TOKEN_DISPATCH",
        "AICOR_POST_REFRESH_COMMAND",
        "snapshot_changed=false",
        "If-None-Match",
        "/api/events",
        "docker compose up -d",
    ):
        assert token in text


def test_deploy_workflow_fails_instead_of_skipping_when_vercel_is_unconfigured():
    """A run must not be green when it deployed nothing.

    The previous workflow wrote ``deploy=false`` and exited 0 when the Vercel
    secrets were absent, so every deploy step was skipped while the run still
    reported success.
    """
    text = (ROOT / ".github" / "workflows" / "deploy-web.yml").read_text(encoding="utf-8")
    document = yaml.safe_load(text)
    jobs = document["jobs"]

    assert "preflight" in jobs
    assert jobs["deploy"]["needs"] == "preflight"
    assert "::error::Vercel deploy cannot run" in text
    assert "exit 1" in text
    assert "deploy=false" not in text
    assert "Skipping Vercel deploy" not in text

    deploy_steps = [step.get("name") for step in jobs["deploy"]["steps"]]
    assert "Deploy to Vercel production" in deploy_steps
    assert "Smoke test the deployment" in deploy_steps

    # The Vercel Git integration owns push deployments; this workflow is the
    # explicit fallback and must not run on every push.
    triggers = document[True] if True in document else document["on"]
    assert "push" not in triggers


def test_verify_workflow_checks_the_live_bundle_without_secrets():
    """A deployment is not done until the public site serves the new build."""
    text = (ROOT / ".github" / "workflows" / "verify-web.yml").read_text(
        encoding="utf-8"
    )
    document = yaml.safe_load(text)
    triggers = document[True] if True in document else document["on"]

    assert document["name"] == "Verify web deployment"
    assert "push" in triggers
    assert "workflow_dispatch" in triggers
    assert "SITE_URL: https://aicor-financial-research.vercel.app" in text
    assert "topbar-text-size" in text
    assert "snapshot_version" in text
    assert "secrets." not in text


def test_crawl_step_publishes_its_own_failure_for_diagnosis():
    """A red crawl (before acceptance) is also invisible without admin rights."""
    text = (ROOT / ".github" / "workflows" / "data-crawl.yml").read_text(
        encoding="utf-8"
    )
    document = yaml.safe_load(text)
    step = next(
        item
        for item in document["jobs"]["crawl"]["steps"]
        if item.get("name") == "Crawl and rebuild dashboard"
    )
    run = step["run"]

    # A failed slot is retried once before the run is marked red.
    assert "for attempt in 1 2; do" in run
    assert 'tee "$log"' in run
    assert 'cp "$log" crawl.log' in run
    assert 'echo "::warning::crawl attempt ${attempt} of 2 failed"' in run
    assert 'echo "::error::${message}"' in run
    assert "tail -n 60 crawl.log" in run
    assert '$GITHUB_STEP_SUMMARY' in run
    # The failing log must also be uploaded with the acceptance diagnostics.
    assert "crawl-attempt-*.log" in text.split("path: |", 1)[1]


def test_crawl_schedule_names_the_two_slots_it_can_keep():
    """An hourly cron ran 3.09 times a day, so the schedule must say two slots."""
    document = yaml.safe_load(
        (ROOT / ".github" / "workflows" / "data-crawl.yml").read_text(encoding="utf-8")
    )
    triggers = document[True] if True in document else document["on"]

    assert document["name"] == "Data crawl (twice daily)"
    assert [item["cron"] for item in triggers["schedule"]] == [
        "17 22 * * *",
        "17 13 * * *",
    ]
    assert not (ROOT / ".github" / "workflows" / "hourly-crawl.yml").exists()

    steps = document["jobs"]["crawl"]["steps"]
    age = next(step for step in steps if step.get("name", "").startswith("Warn when"))
    assert "--max-age-hours 16" in age["run"]


def test_crawl_accepts_force_commit_from_workflow_and_repository_dispatch():
    """An external cron must be able to refresh generated_at, not just data."""
    text = (ROOT / ".github" / "workflows" / "data-crawl.yml").read_text(
        encoding="utf-8"
    )

    assert "github.event.client_payload.force_commit" in text
    assert 'if [ "$EVENT_NAME" = "repository_dispatch" ]' in text
    assert '&& [ "$PAYLOAD_FORCE" = "true" ]' in text
    assert "steps.force.outputs.value == 'true'" in text
    assert "--force" in text


def test_watchdog_is_callable_externally_and_alerts_when_stale():
    """A stale snapshot needs an outside trigger and a visible alert."""
    text = (ROOT / ".github" / "workflows" / "data-watchdog.yml").read_text(
        encoding="utf-8"
    )
    document = yaml.safe_load(text)
    triggers = document[True] if True in document else document["on"]

    assert triggers["repository_dispatch"]["types"] == ["check-freshness"]
    assert document["permissions"]["issues"] == "write"
    assert "gh workflow run data-crawl.yml" in text
    assert "force_commit=true" in text
    assert "snapshot-stale" in text
    assert "gh issue create" in text
    assert "gh issue close" in text


def test_crawl_workflow_keeps_acceptance_evidence_for_diagnosis():
    text = (ROOT / ".github" / "workflows" / "data-crawl.yml").read_text(
        encoding="utf-8"
    )

    # The failing check is only visible in acceptance.log and the evidence JSON
    # the acceptance run writes, so a red gate must publish both.
    assert "docs/evidence/acceptance_*.json" in text
    assert "aicor-acceptance-log-attempt-${{ github.run_attempt }}" in text


def test_crawl_workflow_publishes_acceptance_failures_to_the_run_summary():
    """The job log needs admin rights, so the run summary must carry the detail.

    The run page and its job summary are readable without signing in; a failing
    acceptance gate has to name the failing contracts/samples there instead of
    only inside the admin-only log.
    """
    text = (ROOT / ".github" / "workflows" / "data-crawl.yml").read_text(
        encoding="utf-8"
    )

    assert "--report acceptance-report.md" in text
    assert 'log="acceptance-attempt-${attempt}.log"' in text
    assert "cat acceptance-report.md" in text
    assert 'tail -n 80 "acceptance-attempt-3.log"' in text
    assert "acceptance-attempt-*.log" in text
    assert "acceptance-report*.md" in text
    assert "$GITHUB_STEP_SUMMARY" in text


def test_crawl_workflow_annotates_failing_contracts_and_samples():
    """Annotations are readable through the public check-runs REST endpoint.

    The job log stays admin-only and artifacts need a signed-in download, so a
    red gate must also publish one ``::error::`` per failing contract/sample,
    escaped (``%``) and capped at GitHub's 10-annotations-per-step limit.
    """
    text = (ROOT / ".github" / "workflows" / "data-crawl.yml").read_text(
        encoding="utf-8"
    )

    assert 'echo "::error::${message}"' in text
    assert '"${line#- }"' in text
    assert '"${message//\'%\'/\'%25\'}"' in text
    assert 'if [ "$emitted" -ge 10 ]; then break; fi' in text
    assert '"- none"|""' in text
    # Only the two "### Failed ..." sections may be annotated; the report also
    # carries counts as "- source samples: ..." bullets above them.
    assert '"### Failed "*) in_failures=1' in text
    assert 'if [ "$in_failures" -ne 1 ]; then continue; fi' in text


def test_vercel_config_runs_the_health_probe_daily():
    """DP-05: a Vercel Cron must call /api/health on the deployed site."""
    document = json.loads((ROOT / "web" / "vercel.json").read_text(encoding="utf-8"))

    assert {"path": "/api/health", "schedule": "0 6 * * *"} in document["crons"]
    # The SPA rewrite must keep excluding /api, otherwise the function is shadowed.
    assert document["rewrites"] == [
        {"source": "/((?!api/).*)", "destination": "/index.html"}
    ]
    assert (ROOT / "web" / "api" / "health.ts").is_file()


def test_vercel_health_function_guards_the_secret_and_dispatches_the_crawl():
    text = (ROOT / "web" / "api" / "health.ts").read_text(encoding="utf-8")

    for token in (
        "CRON_SECRET",
        "timingSafeEqual",
        "/data/manifest.json",
        "refresh-snapshot",
        "GITHUB_TOKEN_DISPATCH",
        "AICOR_GITHUB_REPOSITORY",
        "AICOR_STALE_AFTER_SECONDS",
        "no-store",
        "503",
    ):
        assert token in text

    # The function lives outside src/, so typecheck has to include it explicitly.
    tsconfig = json.loads((ROOT / "web" / "tsconfig.json").read_text(encoding="utf-8"))
    assert "api" in tsconfig["include"]


def test_ci_runs_playwright_against_the_production_build():
    """The e2e suite only protects the build if CI runs it on `dist/`."""
    document = yaml.safe_load(
        (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    )
    steps = document["jobs"]["web"]["steps"]
    runs = [step.get("run", "") for step in steps]
    joined = " ".join(runs)

    build = next(index for index, run in enumerate(runs) if "npm run build" in run)
    e2e = next(index for index, run in enumerate(runs) if "npm run test:e2e" in run)
    assert build < e2e, "the build must run before the preview server is used"
    assert "playwright install" in joined
    assert any(step.get("if") == "failure()" for step in steps), "keep traces for failures"

    config = (ROOT / "web" / "playwright.config.ts").read_text(encoding="utf-8")
    assert "npm run preview" in config
    assert (ROOT / "web" / "e2e" / "a11y.spec.ts").is_file()


def test_ci_enforces_the_snapshot_retention_rule_with_full_history():
    """DP-07: the rule needs a job, and a shallow clone would hide history."""
    document = yaml.safe_load(
        (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    )
    job = document["jobs"]["retention"]
    checkout = next(
        step for step in job["steps"] if step.get("uses", "").startswith("actions/checkout")
    )

    assert checkout["with"]["fetch-depth"] == 0
    # Trees and commits are still fetched, so `git log -- <path>` keeps working.
    assert checkout["with"]["filter"] == "blob:none"
    runs = " ".join(step.get("run", "") for step in job["steps"])
    assert "python -m scripts.snapshot_history --min 10" in runs


def test_vercel_rollback_runbook_covers_promote_revert_and_retention():
    """DP-07: rollback must be written down with an enforceable retention rule."""
    text = (ROOT / "docs" / "ops" / "vercel.md").read_text(encoding="utf-8")

    for token in (
        "/api/health",
        "Promote to Production",
        "git revert",
        "push origin main",
        "≥ 10",
        "python -m scripts.snapshot_history --min 10",
        "fetch-depth",
    ):
        assert token in text
