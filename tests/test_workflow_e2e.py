from __future__ import annotations

import json
from pathlib import Path

from truth_engine.cli import main
from truth_engine.models import (
    AuthenticityStatus,
    Claim,
    ClaimKind,
    ClaimEvidenceLink,
    ConfidenceLabel,
    EntailmentAssessment,
    Evidence,
    EvidenceDirection,
    EvidenceStatus,
    FreshnessStatus,
    ReviewMethod,
    ScopeMatch,
    SourceType,
)
from truth_engine.storage import SQLiteStore


def _write_jsonl(path: Path, record: object) -> None:
    payload = record.model_dump(mode="json")  # type: ignore[attr-defined]
    path.write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")


def test_offline_claim_evidence_adjudication_workflow(tmp_path: Path, capsys) -> None:
    database = tmp_path / "truth-engine.sqlite3"
    assert main(["init", "--db", str(database)]) == 0
    capsys.readouterr()

    assert main([
        "run", "create", "--task-type", "FACTUAL", "--language", "en",
        "--risk", "LOW", "--mode", "AUTO", "--db", str(database),
    ]) == 0
    run_payload = json.loads(capsys.readouterr().out)
    run_id = run_payload["run_id"]

    claim = Claim(
        run_id=run_id,
        text="A standard calendar week has seven days.",
        language="en",
        claim_kind=ClaimKind.FACTUAL,
        evidence_status=EvidenceStatus.NOT_ASSESSED,
        confidence_label=ConfidenceLabel.NOT_ASSESSABLE,
        created_by="test-operator",
    )
    evidence = Evidence(
        run_id=run_id,
        source_title="Supplied reference",
        source_type=SourceType.PRIMARY,
        publisher_or_origin="Test source packet",
        locator="urn:test:calendar-week",
        supporting_passage_or_data_ref="A standard calendar week consists of seven days.",
        authenticity_status=AuthenticityStatus.NOT_CHECKED,
        freshness_status=FreshnessStatus.NOT_ASSESSED,
    )
    link = ClaimEvidenceLink(
        run_id=run_id,
        claim_id=claim.claim_id,
        evidence_id=evidence.evidence_id,
        direction=EvidenceDirection.SUPPORTS,
        entailment_assessment=EntailmentAssessment.FULL,
        scope_match=ScopeMatch.MATCH,
        review_method=ReviewMethod.IMPORTED_ASSERTION,
        rationale="Imported assertion; no review is claimed yet.",
    )
    claim_file = tmp_path / "claim.jsonl"
    evidence_file = tmp_path / "evidence.jsonl"
    link_file = tmp_path / "link.jsonl"
    _write_jsonl(claim_file, claim)
    _write_jsonl(evidence_file, evidence)
    _write_jsonl(link_file, link)

    for kind, path in (("claim", claim_file), ("evidence", evidence_file), ("link", link_file)):
        assert main(["import-jsonl", "--kind", kind, "--input", str(path), "--db", str(database)]) == 0
        capsys.readouterr()

    assert main([
        "link", "review", "--link-id", link.link_id,
        "--reviewer-id", "local-owner",
        "--rationale", "Reviewed the supplied passage against the claim scope.",
        "--db", str(database),
    ]) == 0
    capsys.readouterr()

    assert main([
        "claim", "adjudicate", "--claim-id", claim.claim_id,
        "--status", "SUPPORTED",
        "--rationale", "The reviewed passage directly supports the scoped claim.",
        "--db", str(database),
    ]) == 0
    capsys.readouterr()

    store = SQLiteStore(database)
    assert store.get_record("claim", claim.claim_id)["evidence_status"] == "SUPPORTED"
    valid, message = store.verify_audit_chain()
    assert valid, message

    with store._connect() as db:  # test a local database tampering scenario
        row = db.execute("SELECT body_json FROM claims WHERE claim_id=?", (claim.claim_id,)).fetchone()
        changed = json.loads(row["body_json"])
        changed["text"] = "Modified without an audit event"
        db.execute(
            "UPDATE claims SET body_json=? WHERE claim_id=?",
            (json.dumps(changed, ensure_ascii=False), claim.claim_id),
        )
    valid, message = store.verify_audit_chain()
    assert not valid
    assert "record hash mismatch" in message