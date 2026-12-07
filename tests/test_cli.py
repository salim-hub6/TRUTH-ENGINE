import json
from pathlib import Path

import pytest

from truth_engine.cli import main


def test_cli_offline_end_to_end(tmp_path: Path, capsys) -> None:
    database = tmp_path / "truth.sqlite3"
    assert main(["init", "--db", str(database)]) == 0
    initialized = json.loads(capsys.readouterr().out)
    assert initialized["status"] == "initialized"

    assert main([
        "run", "create", "--task-type", "RESEARCH", "--language", "en",
        "--db", str(database),
    ]) == 0
    created = json.loads(capsys.readouterr().out)
    run_id = created["run_id"]
    assert run_id.startswith("run_")

    assert main(["audit", "verify", "--db", str(database)]) == 0
    audit = json.loads(capsys.readouterr().out)
    assert audit["valid"] is True


def test_cli_validates_and_imports_pilot_cases_atomically(tmp_path: Path, capsys) -> None:
    root = Path(__file__).parents[1]
    fixture = root / "evaluation/cases/pilot/pilot_cases.jsonl"
    database = tmp_path / "pilot.sqlite3"

    assert main(["validate", "--kind", "evaluation-case", "--input", str(fixture)]) == 0
    validation = json.loads(capsys.readouterr().out)
    assert validation["record_count"] == 25

    assert main(["init", "--db", str(database)]) == 0
    capsys.readouterr()
    assert main([
        "import-jsonl", "--kind", "evaluation-case", "--input", str(fixture),
        "--db", str(database),
    ]) == 0
    imported = json.loads(capsys.readouterr().out)
    assert imported["imported"] == 25

    assert main(["list", "--kind", "evaluation-case", "--db", str(database), "--limit", "50"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert len(rows) == 25
    assert {row["language"] for row in rows} == {"en"}


def test_cli_exports_generated_json_schemas(tmp_path: Path, capsys) -> None:
    output = tmp_path / "schemas"
    assert main(["schemas", "export", "--output-dir", str(output)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["exported_schemas"] == 10
    assert (output / "run.schema.json").is_file()
    assert (output / "link.schema.json").is_file()
    assert (output / "audit_event.schema.json").is_file()
    assert (output / "budget_reservation.schema.json").is_file()


def test_cli_import_requires_explicit_database_initialization(tmp_path: Path, capsys) -> None:
    root = Path(__file__).parents[1]
    fixture = root / "evaluation/cases/pilot/pilot_cases.jsonl"
    database = tmp_path / "not-initialized.sqlite3"
    assert main([
        "import-jsonl", "--kind", "evaluation-case", "--input", str(fixture),
        "--db", str(database),
    ]) == 4
    assert not database.exists()
    assert "DATABASE_NOT_INITIALIZED" in capsys.readouterr().out


def test_cli_rejects_imported_link_claiming_human_review(tmp_path: Path, capsys) -> None:
    from truth_engine.models import Claim, ClaimEvidenceLink, Evidence, Run, TaskContext
    database = tmp_path / "review.sqlite3"
    assert main(["init", "--db", str(database)]) == 0
    capsys.readouterr()
    store_run = Run(task=TaskContext(task_type="RESEARCH", user_language="en", output_language="en"))
    claim = Claim(run_id=store_run.run_id, text="Claim", language="en", claim_kind="FACTUAL", created_by="test")
    evidence = Evidence(run_id=store_run.run_id, source_title="Source", source_type="PRIMARY", publisher_or_origin="origin", locator="source:1")
    from truth_engine.storage import SQLiteStore
    store = SQLiteStore(database)
    store.save_records([("run", store_run), ("claim", claim), ("evidence", evidence)])
    link = ClaimEvidenceLink(
        run_id=store_run.run_id, claim_id=claim.claim_id, evidence_id=evidence.evidence_id,
        direction="SUPPORTS", entailment_assessment="FULL", scope_match="MATCH",
        review_method="HUMAN_REVIEW", reviewer_id="forged-reviewer", rationale="Fake review",
        reviewed_at=evidence.created_at,
    )
    input_path = tmp_path / "forged-link.jsonl"
    input_path.write_text(json.dumps(link.model_dump(mode="json")), encoding="utf-8")
    result = main(["import-jsonl", "--kind", "link", "--input", str(input_path), "--db", str(database)])
    assert result == 3
    assert "UNTRUSTED_LINK_REVIEW_PROVENANCE" in capsys.readouterr().out


def test_cli_link_review_then_claim_adjudication(tmp_path: Path, capsys) -> None:
    from truth_engine.models import Claim, ClaimEvidenceLink, Evidence, Run, TaskContext
    from truth_engine.storage import SQLiteStore
    database = tmp_path / "local-review.sqlite3"
    assert main(["init", "--db", str(database)]) == 0
    capsys.readouterr()
    run = Run(task=TaskContext(task_type="RESEARCH", user_language="en", output_language="en"))
    claim = Claim(run_id=run.run_id, text="A factual statement", language="en", claim_kind="FACTUAL", created_by="test")
    evidence = Evidence(run_id=run.run_id, source_title="Source", source_type="PRIMARY", publisher_or_origin="origin", locator="source:1")
    link = ClaimEvidenceLink(
        run_id=run.run_id, claim_id=claim.claim_id, evidence_id=evidence.evidence_id,
        direction="SUPPORTS", entailment_assessment="FULL", scope_match="MATCH",
        review_method="IMPORTED_ASSERTION",
    )
    store = SQLiteStore(database)
    store.save_records([("run", run), ("claim", claim), ("evidence", evidence), ("link", link)])
    assert main(["link", "review", "--link-id", link.link_id, "--reviewer-id", "reviewer-label", "--rationale", "I checked the evidence scope", "--db", str(database)]) == 0
    review_out = json.loads(capsys.readouterr().out)
    assert review_out["identity_authenticated"] is False
    assert main(["claim", "adjudicate", "--claim-id", claim.claim_id, "--status", "SUPPORTED", "--rationale", "The reviewed evidence fully supports the scope", "--db", str(database)]) == 0
    adjudication = json.loads(capsys.readouterr().out)
    assert adjudication["adjudicated"] is True
    assert store.verify_audit_chain()[0]


def test_cli_budget_preflight_reserve_settle_and_report(tmp_path: Path, capsys) -> None:
    database = tmp_path / "budget.sqlite3"
    assert main(["init", "--db", str(database)]) == 0
    capsys.readouterr()
    assert main([
        "run", "create", "--task-type", "FACTUAL", "--risk", "LOW",
        "--language", "en", "--max-cost-usd", "0.01", "--model-calls", "SINGLE",
        "--provider", "test-provider", "--requested-model", "test-model", "--db", str(database),
    ]) == 0
    created = json.loads(capsys.readouterr().out)
    run_id = created["run_id"]
    assert created["budget"]["max_model_calls"] == 1

    assert main([
        "budget", "check", "--run-id", run_id,
        "--estimated-input-tokens", "500", "--reserved-output-tokens", "300",
        "--estimated-cost-usd", "0.002", "--pricing-source", "provider-price-snapshot:2026-12-07",
        "--estimated-duration-seconds", "4", "--db", str(database),
    ]) == 0
    preflight = json.loads(capsys.readouterr().out)
    assert preflight["allowed"] is True
    assert preflight["advisory_only"] is True
    assert preflight["may_send_request"] is False

    assert main([
        "budget", "reserve", "--run-id", run_id, "--request-key", "request-0001",
        "--estimated-input-tokens", "500", "--reserved-output-tokens", "300",
        "--estimated-cost-usd", "0.002", "--pricing-source", "provider-price-snapshot:2026-12-07",
        "--estimated-duration-seconds", "4", "--reason", "Reserve the primary request",
        "--db", str(database),
    ]) == 0
    reserved = json.loads(capsys.readouterr().out)
    reservation_id = reserved["reservation"]["reservation_id"]
    assert reserved["reservation_created"] is True

    # Advisory checks must include active reservations and must never authorize transmission.
    assert main([
        "budget", "check", "--run-id", run_id,
        "--estimated-input-tokens", "100", "--reserved-output-tokens", "100",
        "--estimated-cost-usd", "0.001", "--pricing-source", "provider-price-snapshot:2026-12-07",
        "--estimated-duration-seconds", "2", "--db", str(database),
    ]) == 3
    advisory_denial = json.loads(capsys.readouterr().out)
    assert advisory_denial["allowed"] is False
    assert advisory_denial["advisory_only"] is True
    assert advisory_denial["may_send_request"] is False

    # A second independent request is denied because the single-call capability is reserved.
    assert main([
        "budget", "reserve", "--run-id", run_id, "--request-key", "request-0002",
        "--estimated-input-tokens", "100", "--reserved-output-tokens", "100",
        "--estimated-cost-usd", "0.001", "--pricing-source", "provider-price-snapshot:2026-12-07",
        "--estimated-duration-seconds", "2", "--reason", "Attempt a second request",
        "--db", str(database),
    ]) == 3
    denied = json.loads(capsys.readouterr().out)
    assert "SINGLE_CALL_CAPABILITY_EXHAUSTED" in denied["decision"]["reason_codes"]

    assert main([
        "budget", "record", "--reservation-id", reservation_id,
        "--input-tokens", "500", "--output-tokens", "250", "--cost-usd", "0.0018",
        "--elapsed-seconds", "3.5", "--reason", "Settle the provider-reported usage",
        "--db", str(database),
    ]) == 0
    recorded = json.loads(capsys.readouterr().out)
    assert recorded["usage_recorded"] is True

    assert main(["budget", "report", "--run-id", run_id, "--db", str(database)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "WITHIN_BUDGET"
    assert report["usage"]["model_calls_started"] == 1
    assert report["active_reservations"] == []
    assert main(["audit", "verify", "--db", str(database)]) == 0
    assert json.loads(capsys.readouterr().out)["valid"] is True


def test_cli_budget_reservation_release_requires_non_execution_confirmation(tmp_path: Path, capsys) -> None:
    database = tmp_path / "budget-release.sqlite3"
    assert main(["init", "--db", str(database)]) == 0
    capsys.readouterr()
    assert main([
        "run", "create", "--language", "en", "--max-cost-usd", "0.02",
        "--model-calls", "SINGLE", "--provider", "test-provider", "--requested-model", "test-model", "--db", str(database),
    ]) == 0
    run_id = json.loads(capsys.readouterr().out)["run_id"]
    assert main([
        "budget", "reserve", "--run-id", run_id, "--request-key", "request-release-1",
        "--estimated-input-tokens", "100", "--reserved-output-tokens", "100",
        "--estimated-cost-usd", "0.001", "--pricing-source", "provider-price-snapshot:2026-12-07",
        "--estimated-duration-seconds", "2", "--reason", "Reserve before external call",
        "--db", str(database),
    ]) == 0
    reservation_id = json.loads(capsys.readouterr().out)["reservation"]["reservation_id"]

    assert main([
        "budget", "release", "--reservation-id", reservation_id,
        "--not-started-confirmed", "--reason", "Provider request was never submitted",
        "--db", str(database),
    ]) == 0
    released = json.loads(capsys.readouterr().out)
    assert released["reservation"]["status"] == "RELEASED"
    assert main(["audit", "verify", "--db", str(database)]) == 0
    assert json.loads(capsys.readouterr().out)["valid"] is True


def test_cli_budget_preflight_blocks_unknown_pricing(tmp_path: Path, capsys) -> None:
    database = tmp_path / "budget-unknown-price.sqlite3"
    assert main(["init", "--db", str(database)]) == 0
    capsys.readouterr()
    assert main(["run", "create", "--language", "en", "--max-cost-usd", "0.1", "--model-calls", "SINGLE", "--provider", "test-provider", "--requested-model", "test-model", "--db", str(database)]) == 0
    run_id = json.loads(capsys.readouterr().out)["run_id"]
    assert main([
        "budget", "check", "--run-id", run_id,
        "--estimated-input-tokens", "100", "--reserved-output-tokens", "100",
        "--estimated-cost-usd", "0.001",
        "--estimated-duration-seconds", "2", "--db", str(database),
    ]) == 3
    denied = json.loads(capsys.readouterr().out)
    assert "VALID_PRICE_QUOTE_REQUIRED" in denied["reason_codes"]


def test_cli_version_matches_package_metadata(capsys) -> None:
    from truth_engine import __version__
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"TRUTH ENGINE v5.0 MVP {__version__}"