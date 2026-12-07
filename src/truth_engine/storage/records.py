"""Record persistence, reference checks, and query operations."""
from __future__ import annotations

import json
import sqlite3
from typing import Any

from ..models import (
    AuditEventType, Check, Claim, ClaimEvidenceLink, Evidence, EvidenceDirection, ReviewMethod,
    EvidenceStatus, EvaluationCase, EvaluationMatrix, EvaluationResult, Run,
    RunStatus, StrictRecord, new_id, record_id,
)
from ..validators import TEValidationError
from .base import canonical_json, record_content_hash, _record_table


class RecordMixin:
    def save_record(self, kind: str, record: StrictRecord, actor_id: str = "local-user") -> None:
        self.save_records([(kind, record)], actor_id=actor_id)

    def save_records(
        self,
        items: list[tuple[str, StrictRecord]],
        actor_id: str = "local-user",
    ) -> None:
        """Validate and persist a batch in one SQLite transaction."""
        if not items:
            raise TEValidationError("EMPTY_BATCH", "At least one record is required")
        expected_types = {
            "run": Run,
            "claim": Claim,
            "evidence": Evidence,
            "link": ClaimEvidenceLink,
            "check": Check,
            "evaluation-case": EvaluationCase,
            "evaluation-matrix": EvaluationMatrix,
            "evaluation-result": EvaluationResult,
        }
        for kind, record in items:
            expected = expected_types.get(kind)
            if expected is None:
                raise TEValidationError("UNKNOWN_RECORD_KIND", f"Unsupported record kind: {kind}")
            if not isinstance(record, expected):
                raise TEValidationError(
                    "RECORD_KIND_MISMATCH",
                    f"{kind} requires {expected.__name__}, received {type(record).__name__}",
                )
            if kind == "evidence" and (
                record.authenticity_status.value != "NOT_CHECKED"
                or record.freshness_status.value != "NOT_ASSESSED"
            ):
                raise TEValidationError(
                    "EVIDENCE_REVIEW_OPERATION_UNAVAILABLE",
                    "Evidence must enter storage without verified authenticity/freshness claims; a reviewed evidence workflow is not yet implemented.",
                )
            if kind == "link" and (
                record.review_method != ReviewMethod.IMPORTED_ASSERTION
                or record.reviewer_id is not None
                or record.reviewed_at is not None
            ):
                raise TEValidationError(
                    "LINK_REVIEW_OPERATION_REQUIRED",
                    "New links must be stored as IMPORTED_ASSERTION; use review_link() for a local user attestation.",
                )
            if kind == "evaluation-case" and (
                record.review_status != "DRAFT" or record.reviewed_by or record.reviewed_at
            ):
                raise TEValidationError(
                    "CASE_REVIEW_OPERATION_UNAVAILABLE",
                    "The MVP can import draft evaluation cases only; reviewed/approved case provenance is not authenticated.",
                )
            if kind == "evaluation-result" and record.state.value != "UNSCORED":
                raise TEValidationError(
                    "RESULT_ADJUDICATION_OPERATION_UNAVAILABLE",
                    "The MVP imports unscored evaluation results only; scoring/adjudication must use a separately reviewed workflow.",
                )

        insertion_order = {
            "run": 0,
            "claim": 1,
            "evidence": 1,
            "link": 2,
            "check": 3,
            "evaluation-case": 4,
            "evaluation-matrix": 5,
            "evaluation-result": 6,
        }
        ordered_items = sorted(items, key=lambda item: insertion_order[item[0]])
        with self._connect() as db:
            for kind, record in ordered_items:
                record_key = record_id(record)
                body = record.model_dump(mode="json")
                body_json = canonical_json(body)
                run_id = getattr(record, "run_id", None)

                if kind == "run":
                    if record.status != RunStatus.CREATED:
                        raise TEValidationError(
                            "RUN_MUST_START_CREATED",
                            "New run records must start in CREATED; use transition_run for later lifecycle states",
                        )
                    db.execute(
                        "INSERT INTO runs(run_id,status,body_json,created_at,updated_at) VALUES(?,?,?,?,?)",
                        (record.run_id, record.status.value, body_json, record.created_at.isoformat(), record.updated_at.isoformat()),
                    )
                elif kind == "claim":
                    db.execute(
                        "INSERT INTO claims(claim_id,run_id,body_json,created_at,updated_at) VALUES(?,?,?,?,?)",
                        (record.claim_id, record.run_id, body_json, record.created_at.isoformat(), record.updated_at.isoformat()),
                    )
                elif kind == "evidence":
                    db.execute(
                        "INSERT INTO evidence(evidence_id,run_id,body_json,created_at) VALUES(?,?,?,?)",
                        (record.evidence_id, record.run_id, body_json, record.created_at.isoformat()),
                    )
                elif kind == "link":
                    parent_runs = db.execute(
                        "SELECT (SELECT run_id FROM claims WHERE claim_id=?), (SELECT run_id FROM evidence WHERE evidence_id=?)",
                        (record.claim_id, record.evidence_id),
                    ).fetchone()
                    if parent_runs[0] != record.run_id or parent_runs[1] != record.run_id:
                        raise TEValidationError("CROSS_RUN_LINK", "Claim, evidence, and link must belong to the same run")
                    db.execute(
                        """INSERT INTO claim_evidence_links
                           (link_id,run_id,claim_id,evidence_id,body_json,direction,entailment_assessment,scope_match,review_method,reviewed_at,created_at)
                           VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                        (
                            record.link_id, record.run_id, record.claim_id, record.evidence_id, body_json,
                            record.direction.value, record.entailment_assessment.value, record.scope_match.value,
                            record.review_method.value,
                            record.reviewed_at.isoformat() if record.reviewed_at else None,
                            record.created_at.isoformat(),
                        ),
                    )
                elif kind == "check":
                    self._verify_check_subject(db, record)
                    db.execute(
                        "INSERT INTO checks(check_id,run_id,subject_type,subject_id,body_json,performed_at) VALUES(?,?,?,?,?,?)",
                        (record.check_id, record.run_id, record.subject_type, record.subject_id, body_json, record.performed_at.isoformat()),
                    )
                elif kind == "evaluation-case":
                    db.execute(
                        "INSERT INTO evaluation_cases(case_id,language,body_json,created_at) VALUES(?,?,?,?)",
                        (record.case_id, record.language, body_json, record.created_at.isoformat()),
                    )
                elif kind == "evaluation-matrix":
                    db.execute(
                        "INSERT INTO evaluation_matrices(matrix_id,body_json,created_at) VALUES(?,?,?)",
                        (record.matrix_id, body_json, record.created_at.isoformat()),
                    )
                elif kind == "evaluation-result":
                    db.execute(
                        "INSERT INTO evaluation_results(result_id,case_id,language,condition,trial,run_id,body_json,created_at) VALUES(?,?,?,?,?,?,?,?)",
                        (record.result_id, record.case_id, record.language, record.condition.value, record.trial, record.run_id, body_json, record.created_at.isoformat()),
                    )

                self._append_audit(
                    db,
                    actor_id=actor_id,
                    event_type=AuditEventType.RECORD_CREATED,
                    payload={
                        "record_kind": kind,
                        "record_id": record_key,
                        "record_sha256": record_content_hash(body),
                    },
                    run_id=run_id,
                )
            for kind, record in ordered_items:
                if kind == "claim" and record.evidence_status in {
                    EvidenceStatus.SUPPORTED,
                    EvidenceStatus.PARTIALLY_SUPPORTED,
                    EvidenceStatus.CONTRADICTED,
                }:
                    self._require_qualifying_claim_link(db, record.claim_id, record.evidence_status)
        self._secure_file_permissions()

    @staticmethod
    def _require_qualifying_claim_link(
        db: sqlite3.Connection,
        claim_id: str,
        status: EvidenceStatus,
    ) -> None:
        direction = (
            EvidenceDirection.CHALLENGES.value
            if status == EvidenceStatus.CONTRADICTED
            else EvidenceDirection.SUPPORTS.value
        )
        if status == EvidenceStatus.SUPPORTED:
            entailment = "entailment_assessment='FULL' AND scope_match='MATCH'"
        else:
            entailment = "entailment_assessment IN ('FULL','PARTIAL') AND scope_match IN ('MATCH','PARTIAL')"
        found = db.execute(
            f"""SELECT 1 FROM claim_evidence_links
                WHERE claim_id=? AND direction=? AND {entailment}
                  AND review_method='LOCAL_USER_ATTESTATION' AND reviewed_at IS NOT NULL
                LIMIT 1""",
            (claim_id, direction),
        ).fetchone()
        if not found:
            raise TEValidationError(
                "CLAIM_STATUS_EVIDENCE_REQUIRED",
                f"{status.value} requires a completed LOCAL_USER_ATTESTATION evidence link with matching scope and entailment",
            )

    @staticmethod
    def _verify_check_subject(db: sqlite3.Connection, check: Any) -> None:
        table_by_type = {
            "RUN": ("runs", "run_id"),
            "CLAIM": ("claims", "claim_id"),
            "EVIDENCE": ("evidence", "evidence_id"),
            "LINK": ("claim_evidence_links", "link_id"),
        }
        table, identifier = table_by_type[check.subject_type]
        found = db.execute(
            f"SELECT run_id FROM {table} WHERE {identifier}=?",
            (check.subject_id,),
        ).fetchone()
        if not found:
            raise TEValidationError("CHECK_SUBJECT_NOT_FOUND", f"Check subject {check.subject_type}:{check.subject_id} does not exist")
        if found["run_id"] != check.run_id:
            raise TEValidationError("CROSS_RUN_CHECK", "Check and subject must belong to the same run")

    def get_record(self, kind: str, identifier: str, language: str | None = None) -> dict[str, Any] | None:
        table = _record_table(kind)
        with self._connect() as db:
            if kind == "evaluation-case":
                row = db.execute(
                    "SELECT body_json FROM evaluation_cases WHERE case_id=? AND language=?",
                    (identifier, language or ""),
                ).fetchone()
            else:
                id_column = {
                    "run": "run_id", "claim": "claim_id", "evidence": "evidence_id",
                    "link": "link_id", "check": "check_id", "evaluation-matrix": "matrix_id",
                    "evaluation-result": "result_id",
                }[kind]
                row = db.execute(f"SELECT body_json FROM {table} WHERE {id_column}=?", (identifier,)).fetchone()
        return json.loads(row["body_json"]) if row else None

    def list_records(self, kind: str, limit: int = 1000) -> list[dict[str, Any]]:
        if limit < 1 or limit > 10000:
            raise TEValidationError("INVALID_LIMIT", "limit must be between 1 and 10000")
        table = _record_table(kind)
        with self._connect() as db:
            if kind == "evaluation-case":
                rows = db.execute(f"SELECT body_json FROM {table} ORDER BY case_id,language LIMIT ?", (limit,)).fetchall()
            else:
                rows = db.execute(f"SELECT body_json FROM {table} ORDER BY rowid LIMIT ?", (limit,)).fetchall()
        return [json.loads(row["body_json"]) for row in rows]
