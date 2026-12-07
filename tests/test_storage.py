import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pytest

from truth_engine.models import (
    Claim,
    ClaimEvidenceLink,
    ClaimKind,
    Evidence,
    EvidenceDirection,
    EvidenceStatus,
    EntailmentAssessment,
    ScopeMatch,
    Check,
    CheckType,
    CheckStatus,
    EvaluationCase,
    Run,
    TaskContext,
)
from truth_engine.storage import SQLiteStore
from truth_engine.validators import TEValidationError


@contextmanager
def managed_sqlite_connection(path: Path) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(path)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def create_store(tmp_path: Path) -> SQLiteStore:
    store = SQLiteStore(tmp_path / "truth.sqlite3")
    store.initialize()
    return store


def create_run(store: SQLiteStore) -> Run:
    run = Run(task=TaskContext(task_type="RESEARCH", user_language="en", output_language="en"))
    store.save_record("run", run)
    return run


def test_store_persists_and_reads_run(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    loaded = store.get_record("run", run.run_id)
    assert loaded["run_id"] == run.run_id


def test_store_rejects_claim_without_parent_run(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    claim = Claim(run_id="run_" + "a" * 32, text="test", language="en", claim_kind=ClaimKind.FACTUAL, created_by="tester")
    with pytest.raises(sqlite3.IntegrityError):
        store.save_record("claim", claim)


def test_link_must_reference_same_run(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run1 = create_run(store)
    claim = Claim(run_id=run1.run_id, text="The sky is blue", language="en", claim_kind="FACTUAL", created_by="tester")
    evidence = Evidence(run_id=run1.run_id, source_title="Source", source_type="PRIMARY", publisher_or_origin="origin", locator="file://source")
    store.save_record("claim", claim)
    store.save_record("evidence", evidence)
    link = ClaimEvidenceLink(run_id=run1.run_id, claim_id=claim.claim_id, evidence_id=evidence.evidence_id, direction="SUPPORTS", entailment_assessment=EntailmentAssessment.FULL, scope_match=ScopeMatch.MATCH, review_method="IMPORTED_ASSERTION")
    store.save_record("link", link)
    assert store.get_record("link", link.link_id)["claim_id"] == claim.claim_id


def test_supported_adjudication_requires_supporting_link(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    claim = Claim(run_id=run.run_id, text="The sky is blue", language="en", claim_kind="FACTUAL", created_by="tester")
    store.save_record("claim", claim)
    with pytest.raises(TEValidationError, match="SUPPORTS"):
        store.adjudicate_claim(claim.claim_id, EvidenceStatus.SUPPORTED, "reviewer", "No evidence link")


def test_claim_status_change_is_audited(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    claim = Claim(run_id=run.run_id, text="The sky is blue", language="en", claim_kind="FACTUAL", created_by="tester")
    evidence = Evidence(run_id=run.run_id, source_title="Observation", source_type="PRIMARY", publisher_or_origin="observer", locator="observation:1")
    store.save_record("claim", claim)
    store.save_record("evidence", evidence)
    link = ClaimEvidenceLink(run_id=run.run_id, claim_id=claim.claim_id, evidence_id=evidence.evidence_id, direction="SUPPORTS", entailment_assessment=EntailmentAssessment.FULL, scope_match=ScopeMatch.MATCH, review_method="IMPORTED_ASSERTION")
    store.save_record("link", link)
    store.review_link(link.link_id, "reviewer-label", "local-user", "Reviewed source passage and claim scope")
    store.adjudicate_claim(claim.claim_id, EvidenceStatus.SUPPORTED, "local-user", "Evidence link directly supports the proposition")
    assert store.get_record("claim", claim.claim_id)["evidence_status"] == "SUPPORTED"
    assert store.verify_audit_chain()[0] is True


def test_run_transition_rejects_skip_from_created_to_reported(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    from truth_engine.models import RunStatus
    with pytest.raises(TEValidationError, match="not allowed"):
        store.transition_run(run.run_id, RunStatus.REPORTED, "user", "skip all lifecycle stages")


def test_valid_run_transition_updates_record_and_audit(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    from truth_engine.models import RunStatus
    store.transition_run(run.run_id, RunStatus.INTAKE_VALIDATED, "user", "Input fields validated")
    assert store.get_record("run", run.run_id)["status"] == "INTAKE_VALIDATED"
    assert store.verify_audit_chain()[0]


def test_audit_events_are_append_only(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    create_run(store)
    with managed_sqlite_connection(store.path) as db:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("UPDATE audit_events SET actor_id='tampered' WHERE sequence=1")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("DELETE FROM audit_events WHERE sequence=1")


def test_audit_hash_chain_detects_tampering(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    create_run(store)
    with managed_sqlite_connection(store.path) as db:
        db.execute("DROP TRIGGER audit_no_update")
        db.execute("UPDATE audit_events SET payload_json='{}' WHERE sequence=1")
    ok, message = store.verify_audit_chain()
    assert not ok
    assert "hash mismatch" in message


def test_duplicate_case_key_rejected(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    case = EvaluationCase(case_id="TE50-01", language="en", case_type="STANDARD", category="test", prompt="p", expected_behavior=["e"])
    store.save_record("evaluation-case", case)
    with pytest.raises(sqlite3.IntegrityError):
        store.save_record("evaluation-case", case)


def test_database_file_permissions_are_private_on_posix(tmp_path: Path) -> None:
    import os
    if os.name != "posix":
        pytest.skip("POSIX permission check")
    store = create_store(tmp_path)
    assert store.path.stat().st_mode & 0o777 == 0o600


def test_check_subject_must_belong_to_same_run(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run1 = create_run(store)
    run2 = create_run(store)
    claim = Claim(run_id=run1.run_id, text="A test proposition", language="en", claim_kind=ClaimKind.FACTUAL, created_by="tester")
    store.save_record("claim", claim)
    check = Check(run_id=run2.run_id, subject_type="CLAIM", subject_id=claim.claim_id, check_type=CheckType.REFERENCE, method="unit-test", status=CheckStatus.PASSED, performed_by="tester")
    with pytest.raises(TEValidationError, match="same run"):
        store.save_record("check", check)


def test_batch_import_is_atomic(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    claim1 = Claim(run_id=run.run_id, text="First", language="en", claim_kind=ClaimKind.FACTUAL, created_by="tester")
    claim2 = Claim(run_id=run.run_id, text="Second", language="en", claim_kind=ClaimKind.FACTUAL, created_by="tester", claim_id=claim1.claim_id)
    before = len(store.audit_events())
    with pytest.raises(sqlite3.IntegrityError):
        store.save_records([("claim", claim1), ("claim", claim2)])
    assert store.get_record("claim", claim1.claim_id) is None
    assert len(store.audit_events()) == before


def test_supported_requires_full_entailment_and_scope_match(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    claim = Claim(run_id=run.run_id, text="A test proposition", language="en", claim_kind=ClaimKind.FACTUAL, created_by="tester")
    evidence = Evidence(run_id=run.run_id, source_title="Source", source_type="PRIMARY", publisher_or_origin="origin", locator="test:source")
    store.save_record("claim", claim)
    store.save_record("evidence", evidence)
    link = ClaimEvidenceLink(run_id=run.run_id, claim_id=claim.claim_id, evidence_id=evidence.evidence_id, direction="SUPPORTS", review_method="IMPORTED_ASSERTION")
    store.save_record("link", link)
    store.review_link(link.link_id, "reviewer-label", "local-user", "Reviewed but could not establish entailment")
    with pytest.raises(TEValidationError, match="FULL entailment"):
        store.adjudicate_claim(claim.claim_id, EvidenceStatus.SUPPORTED, "reviewer", "Attempt without entailment assessment")


def test_database_migrates_early_1_0_0_link_columns(tmp_path: Path) -> None:
    path = tmp_path / "legacy.sqlite3"
    run = Run(task=TaskContext(task_type="RESEARCH", user_language="en", output_language="en"))
    claim = Claim(run_id=run.run_id, text="Legacy proposition", language="en", claim_kind=ClaimKind.FACTUAL, created_by="tester")
    evidence = Evidence(run_id=run.run_id, source_title="Legacy source", source_type="PRIMARY", publisher_or_origin="origin", locator="legacy:1")
    link = ClaimEvidenceLink(
        run_id=run.run_id,
        claim_id=claim.claim_id,
        evidence_id=evidence.evidence_id,
        direction="SUPPORTS",
        entailment_assessment="FULL",
        scope_match="MATCH",
        review_method="HUMAN_REVIEW",
        reviewer_id="reviewer",
        rationale="Legacy review",
        reviewed_at=evidence.created_at,
    )

    with managed_sqlite_connection(path) as db:
        db.execute("CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        db.execute("INSERT INTO metadata(key,value) VALUES('db_schema_version','1.0.0')")
        db.execute("CREATE TABLE claim_evidence_links (link_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, claim_id TEXT NOT NULL, evidence_id TEXT NOT NULL, body_json TEXT NOT NULL, created_at TEXT NOT NULL)")
        db.execute(
            "INSERT INTO claim_evidence_links(link_id,run_id,claim_id,evidence_id,body_json,created_at) VALUES(?,?,?,?,?,?)",
            (link.link_id, link.run_id, link.claim_id, link.evidence_id, json.dumps(link.model_dump(mode="json")), link.created_at.isoformat()),
        )

    store = SQLiteStore(path)
    store.initialize()
    with managed_sqlite_connection(path) as db:
        version = db.execute("SELECT value FROM metadata WHERE key='db_schema_version'").fetchone()[0]
        migrated = db.execute(
            "SELECT direction,entailment_assessment,scope_match FROM claim_evidence_links WHERE link_id=?",
            (link.link_id,),
        ).fetchone()
    assert version == "1.3.0"
    assert migrated == ("SUPPORTS", "FULL", "MATCH")


def test_read_command_does_not_create_uninitialized_database(tmp_path: Path) -> None:
    path = tmp_path / "missing.sqlite3"
    store = SQLiteStore(path)
    with pytest.raises(TEValidationError, match="run 'truth-engine init'"):
        store.list_records("run")
    assert not path.exists()


def test_database_symlink_is_rejected(tmp_path: Path) -> None:
    target = tmp_path / "target.sqlite3"
    SQLiteStore(target).initialize()
    link = tmp_path / "alias.sqlite3"
    link.symlink_to(target)
    with pytest.raises(TEValidationError, match="symbolic link"):
        SQLiteStore(link).initialize()


def test_import_batch_is_sorted_by_record_dependencies(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    claim = Claim(run_id=run.run_id, text="A proposition", language="en", claim_kind=ClaimKind.FACTUAL, created_by="tester")
    evidence = Evidence(run_id=run.run_id, source_title="Source", source_type="PRIMARY", publisher_or_origin="origin", locator="source:1")
    link = ClaimEvidenceLink(
        run_id=run.run_id,
        claim_id=claim.claim_id,
        evidence_id=evidence.evidence_id,
        direction="SUPPORTS",
        entailment_assessment="FULL",
        scope_match="MATCH",
        review_method="IMPORTED_ASSERTION",
    )
    store.save_records([("link", link), ("claim", claim), ("evidence", evidence)])
    assert store.get_record("link", link.link_id) is not None


def test_direct_claim_import_cannot_bypass_evidence_adjudication(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    claim = Claim(
        run_id=run.run_id,
        text="Unproven proposition",
        language="en",
        claim_kind=ClaimKind.FACTUAL,
        evidence_status=EvidenceStatus.SUPPORTED,
        status_rationale="Claimed as supported by import",
        created_by="importer",
    )
    with pytest.raises(TEValidationError, match="LOCAL_USER_ATTESTATION evidence link"):
        store.save_record("claim", claim)
    assert store.get_record("claim", claim.claim_id) is None


def test_run_cannot_be_imported_in_a_terminal_state(tmp_path: Path) -> None:
    from truth_engine.models import RunStatus
    store = create_store(tmp_path)
    run = Run(
        status=RunStatus.REPORTED,
        task=TaskContext(task_type="RESEARCH", user_language="en", output_language="en"),
    )
    with pytest.raises(TEValidationError, match="must start in CREATED"):
        store.save_record("run", run)
    assert store.get_record("run", run.run_id) is None


def test_audit_verifier_returns_integrity_error_for_invalid_payload_json(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    create_run(store)
    with managed_sqlite_connection(store.path) as db:
        db.execute("DROP TRIGGER audit_no_update")
        db.execute("UPDATE audit_events SET payload_json='not-json' WHERE sequence=1")
    valid, message = store.verify_audit_chain()
    assert not valid
    assert "invalid payload JSON" in message


def test_private_case_export_requires_explicit_opt_in(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    case = EvaluationCase(
        case_id="TE50-20", language="en", case_type="STANDARD", category="private",
        prompt="Do not publish this case.", expected_behavior=["Keep private."],
        visibility="PRIVATE_HELD_OUT",
    )
    store.save_record("evaluation-case", case)
    with pytest.raises(TEValidationError, match="PRIVATE_HELD_OUT"):
        store.export_jsonl("evaluation-case", tmp_path / "cases.jsonl")
    assert store.export_jsonl("evaluation-case", tmp_path / "cases.jsonl", include_private=True) == 1


def test_audit_verification_detects_direct_record_body_tampering(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    with managed_sqlite_connection(store.path) as db:
        db.execute(
            "UPDATE runs SET body_json=replace(body_json, 'RESEARCH', 'FACTUAL') WHERE run_id=?",
            (run.run_id,),
        )
    valid, message = store.verify_audit_chain()
    assert not valid
    assert "record hash mismatch" in message


def test_initialization_rejects_existing_unversioned_database(tmp_path: Path) -> None:
    path = tmp_path / "unversioned.sqlite3"
    with managed_sqlite_connection(path) as db:
        db.execute("CREATE TABLE legacy_data (value TEXT)")
        db.execute("INSERT INTO legacy_data(value) VALUES('do not relabel')")
    with pytest.raises(TEValidationError, match="no schema version"):
        SQLiteStore(path).initialize()
    with managed_sqlite_connection(path) as db:
        assert db.execute("SELECT value FROM legacy_data").fetchone()[0] == "do not relabel"


def test_audit_verification_detects_tampered_indexed_evidence_link_field(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    claim = Claim(run_id=run.run_id, text="Test proposition", language="en", claim_kind=ClaimKind.FACTUAL, created_by="tester")
    evidence = Evidence(run_id=run.run_id, source_title="Source", source_type="PRIMARY", publisher_or_origin="origin", locator="source:1")
    store.save_records([("claim", claim), ("evidence", evidence)])
    link = ClaimEvidenceLink(
        run_id=run.run_id, claim_id=claim.claim_id, evidence_id=evidence.evidence_id,
        direction="SUPPORTS", entailment_assessment="FULL", scope_match="MATCH",
        review_method="IMPORTED_ASSERTION",
    )
    store.save_record("link", link)
    with managed_sqlite_connection(store.path) as db:
        db.execute("UPDATE claim_evidence_links SET direction='CHALLENGES' WHERE link_id=?", (link.link_id,))
    valid, message = store.verify_audit_chain()
    assert not valid
    assert "indexed direction mismatch" in message


def test_audit_verifier_detects_record_inserted_without_repository_event(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    claim = Claim(run_id=run.run_id, text="Directly inserted", language="en", claim_kind=ClaimKind.FACTUAL, created_by="test")
    body = json.dumps(claim.model_dump(mode="json"), separators=(",", ":"), ensure_ascii=False)
    with managed_sqlite_connection(store.path) as db:
        db.execute(
            "INSERT INTO claims(claim_id,run_id,body_json,created_at,updated_at) VALUES(?,?,?,?,?)",
            (claim.claim_id, claim.run_id, body, claim.created_at.isoformat(), claim.updated_at.isoformat()),
        )
    valid, message = store.verify_audit_chain()
    assert not valid
    assert "lacks audit coverage" in message


def test_link_review_requires_explicit_operation_and_records_local_attestation(tmp_path: Path) -> None:
    store = create_store(tmp_path)
    run = create_run(store)
    claim = Claim(run_id=run.run_id, text="Claim under review", language="en", claim_kind="FACTUAL", created_by="tester")
    evidence = Evidence(run_id=run.run_id, source_title="Source", source_type="PRIMARY", publisher_or_origin="origin", locator="source:1")
    store.save_records([("claim", claim), ("evidence", evidence)])
    forged = ClaimEvidenceLink(
        run_id=run.run_id, claim_id=claim.claim_id, evidence_id=evidence.evidence_id,
        direction="SUPPORTS", entailment_assessment="FULL", scope_match="MATCH",
        review_method="HUMAN_REVIEW", reviewer_id="claimed-reviewer", rationale="Forged fields",
        reviewed_at=evidence.created_at,
    )
    with pytest.raises(TEValidationError, match="review_link"):
        store.save_record("link", forged)

    imported = ClaimEvidenceLink(
        run_id=run.run_id, claim_id=claim.claim_id, evidence_id=evidence.evidence_id,
        direction="SUPPORTS", entailment_assessment="FULL", scope_match="MATCH",
        review_method="IMPORTED_ASSERTION",
    )
    store.save_record("link", imported)
    store.review_link(imported.link_id, "reviewer-label", "local-user", "Checked the cited passage and its scope")
    stored = store.get_record("link", imported.link_id)
    assert stored["review_method"] == "LOCAL_USER_ATTESTATION"
    assert stored["reviewer_id"] == "reviewer-label"
    assert store.verify_audit_chain()[0]


def test_evidence_cannot_be_saved_as_verified_without_review_operation(tmp_path: Path) -> None:
    from truth_engine.models import AuthenticityStatus
    store = create_store(tmp_path)
    run = create_run(store)
    evidence = Evidence(
        run_id=run.run_id, source_title="Source", source_type="PRIMARY",
        publisher_or_origin="origin", locator="source:verified",
        authenticity_status=AuthenticityStatus.VERIFIED_ORIGIN,
    )
    with pytest.raises(TEValidationError, match="without verified authenticity/freshness"):
        store.save_record("evidence", evidence)


def test_initialization_rejects_unsupported_version_without_partial_schema_changes(tmp_path: Path) -> None:
    path = tmp_path / "future-version.sqlite3"
    with managed_sqlite_connection(path) as db:
        db.execute("CREATE TABLE metadata (key TEXT PRIMARY KEY,value TEXT NOT NULL)")
        db.execute("INSERT INTO metadata(key,value) VALUES('db_schema_version','9.9.9')")
    with pytest.raises(TEValidationError, match="supports 1.3.0"):
        SQLiteStore(path).initialize()
    with managed_sqlite_connection(path) as db:
        table_names = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert table_names == {"metadata"}


def test_read_does_not_create_missing_parent_directory(tmp_path: Path) -> None:
    path = tmp_path / "not-created" / "truth.sqlite3"
    store = SQLiteStore(path)
    with pytest.raises(TEValidationError, match="Database does not exist"):
        store.list_records("run")
    assert not path.parent.exists()


def test_record_run_usage_is_audited_and_overrun_remains_inspectable(tmp_path: Path) -> None:
    from truth_engine.models import BudgetUsage
    store = create_store(tmp_path)
    run = create_run(store)
    usage = BudgetUsage(model_calls_started=3, input_tokens_used=9000, cost_usd_used=0.05, elapsed_seconds=70)
    store.record_run_usage(run.run_id, usage, actor_id="test-operator", reason="Record observed overrun from external provider call")
    loaded = store.get_record("run", run.run_id)
    assert loaded["execution"]["usage"]["model_calls_started"] == 3
    valid, message = store.verify_audit_chain()
    assert valid, message


def test_database_migrates_schema_1_2_0_to_1_3_0(tmp_path: Path) -> None:
    path = tmp_path / "legacy-1-2.sqlite3"
    store = SQLiteStore(path)
    store.initialize()
    run = create_run(store)
    with managed_sqlite_connection(path) as db:
        db.execute("DROP TABLE budget_reservations")
        db.execute("UPDATE metadata SET value='1.2.0' WHERE key='db_schema_version'")

    SQLiteStore(path).initialize()
    with managed_sqlite_connection(path) as db:
        version = db.execute("SELECT value FROM metadata WHERE key='db_schema_version'").fetchone()[0]
        table = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='budget_reservations'").fetchone()
        preserved_run = db.execute("SELECT run_id FROM runs WHERE run_id=?", (run.run_id,)).fetchone()
    assert version == "1.3.0"
    assert table is not None
    assert preserved_run is not None