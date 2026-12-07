"""Controlled run transitions and claim evidence adjudication."""
from __future__ import annotations

import json
import re
import sqlite3

from ..models import (
    AuditEventType, BudgetGateDecision, BudgetReservation, BudgetReservationStatus, BudgetUsage,
    EvidenceDirection, EvidenceStatus, ReviewMethod, Run, RunStatus, ObservedModelCallUsage,
    record_model_call_usage, authorize_model_call, utc_now,
)
from ..validators import TEValidationError
from .base import canonical_json, record_content_hash, RUN_TRANSITIONS


class OperationsMixin:

    def record_budget_preflight(self, run_id: str, decision: dict, actor_id: str, reason: str) -> None:
        """Append the allow/deny decision for a planned request to the audit trail."""
        if not actor_id.strip():
            raise TEValidationError("ACTOR_REQUIRED", "An actor label is required")
        if not reason.strip():
            raise TEValidationError("PREFLIGHT_REASON_REQUIRED", "A reason is required for a budget preflight")
        with self._connect() as db:
            exists = db.execute("SELECT 1 FROM runs WHERE run_id=?", (run_id,)).fetchone()
            if exists is None:
                raise TEValidationError("RUN_NOT_FOUND", f"Run not found: {run_id}")
            self._append_audit(
                db,
                actor_id=actor_id,
                event_type=AuditEventType.BUDGET_PREFLIGHT_CHECKED,
                payload={"decision": decision, "reason": reason.strip()},
                run_id=run_id,
            )

    def record_run_usage(self, run_id: str, usage: BudgetUsage, actor_id: str, reason: str) -> None:
        """Persist observed usage and an audit hash, including over-budget outcomes."""
        if not actor_id.strip():
            raise TEValidationError("ACTOR_REQUIRED", "An actor label is required")
        if not reason.strip():
            raise TEValidationError("USAGE_REASON_REQUIRED", "A reason is required when recording run usage")
        with self._connect() as db:
            row = db.execute("SELECT body_json,status FROM runs WHERE run_id=?", (run_id,)).fetchone()
            if row is None:
                raise TEValidationError("RUN_NOT_FOUND", f"Run not found: {run_id}")
            body = json.loads(row["body_json"])
            body["execution"]["usage"] = usage.model_dump(mode="json")
            body["updated_at"] = utc_now().isoformat().replace("+00:00", "Z")
            Run.model_validate(body)
            db.execute(
                "UPDATE runs SET body_json=?,updated_at=? WHERE run_id=?",
                (canonical_json(body), body["updated_at"], run_id),
            )
            self._append_audit(
                db,
                actor_id=actor_id,
                event_type=AuditEventType.BUDGET_USAGE_RECORDED,
                payload={
                    "record_kind": "run",
                    "record_id": run_id,
                    "record_sha256": record_content_hash(body),
                    "reason": reason.strip(),
                    "usage": usage.model_dump(mode="json"),
                },
                run_id=run_id,
            )

    def _reserved_budget_usage(self, db: sqlite3.Connection, run: Run) -> BudgetUsage:
        """Combine observed usage with active reservations conservatively."""
        rows = db.execute(
            "SELECT body_json FROM budget_reservations WHERE run_id=? AND status=?",
            (run.run_id, BudgetReservationStatus.RESERVED.value),
        ).fetchall()
        reservations = [BudgetReservation.model_validate(json.loads(row["body_json"])) for row in rows]
        actual = run.execution.usage
        return BudgetUsage(
            model_calls_started=actual.model_calls_started + len(reservations),
            tool_calls_started=actual.tool_calls_started,
            review_rounds_started=actual.review_rounds_started + sum(int(r.review_round) for r in reservations),
            retries_used=actual.retries_used + sum(int(r.retry) for r in reservations),
            input_tokens_used=actual.input_tokens_used + sum(r.estimated_input_tokens for r in reservations),
            output_tokens_used=actual.output_tokens_used + sum(r.reserved_output_tokens for r in reservations),
            cost_usd_used=actual.cost_usd_used + sum(r.estimated_cost_usd for r in reservations),
            elapsed_seconds=actual.elapsed_seconds + sum(r.estimated_duration_seconds for r in reservations),
            peak_parallel_reviewers=max(
                [actual.peak_parallel_reviewers, *(r.active_parallel_reviewers for r in reservations)]
            ),
        )

    def reserve_budget_request(
        self, *, run_id: str, request_key: str, estimated_input_tokens: int,
        reserved_output_tokens: int, estimated_cost_usd: float | None,
        pricing_source: str | None, estimated_duration_seconds: float,
        review_round: bool = False, retry: bool = False,
        active_parallel_reviewers: int = 0, actor_id: str = "local-user",
        reason: str = "Atomic budget reservation",
    ) -> tuple[BudgetReservation | None, BudgetGateDecision]:
        """Atomically check and reserve a request so concurrent callers cannot double-spend a run.

        A RESERVED row deliberately has no automatic expiry. After a process crash, it
        fails closed until the caller reconciles the provider outcome and settles or
        explicitly releases the reservation.
        """
        if not actor_id.strip() or not reason.strip():
            raise TEValidationError("BUDGET_RESERVATION_METADATA_REQUIRED", "Actor and reason are required")
        if not isinstance(request_key, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{7,127}", request_key):
            raise TEValidationError("INVALID_REQUEST_KEY", "request_key must be 8-128 safe ASCII characters (letters, digits, dot, underscore, colon, hyphen)")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            run_row = db.execute("SELECT body_json FROM runs WHERE run_id=?", (run_id,)).fetchone()
            if run_row is None:
                raise TEValidationError("RUN_NOT_FOUND", f"Run not found: {run_id}")
            run = Run.model_validate(json.loads(run_row["body_json"]))
            existing = db.execute(
                "SELECT status FROM budget_reservations WHERE run_id=? AND request_key=?",
                (run_id, request_key),
            ).fetchone()
            if existing is not None:
                decision = BudgetGateDecision(
                    allowed=False,
                    reason_codes=["BUDGET_REQUEST_KEY_REUSED"],
                )
                self._append_audit(
                    db, actor_id=actor_id, event_type=AuditEventType.BUDGET_PREFLIGHT_CHECKED,
                    payload={
                        "decision": decision.model_dump(mode="json"),
                        "reason": reason.strip(),
                        "request_key": request_key,
                        "existing_reservation_status": existing["status"],
                    },
                    run_id=run_id,
                )
                return None, decision
            effective_usage = self._reserved_budget_usage(db, run)
            decision = authorize_model_call(
                run.execution.budget, effective_usage,
                estimated_input_tokens=estimated_input_tokens,
                reserved_output_tokens=reserved_output_tokens,
                estimated_cost_usd=estimated_cost_usd, pricing_source=pricing_source,
                estimated_duration_seconds=estimated_duration_seconds,
                review_round=review_round, retry=retry,
                active_parallel_reviewers=active_parallel_reviewers,
                separate_contexts_available=(run.execution.capability_snapshot.separate_contexts.value == "AVAILABLE"),
                distinct_reviewer_instances_available=(
                    run.execution.capability_snapshot.distinct_agent_instances.value == "AVAILABLE"
                    or run.execution.capability_snapshot.distinct_model_instances.value == "AVAILABLE"
                ),
                model_call_capability=run.execution.capability_snapshot.model_calls,
            )
            decision_payload = decision.model_dump(mode="json")
            if not decision.allowed:
                self._append_audit(
                    db, actor_id=actor_id, event_type=AuditEventType.BUDGET_PREFLIGHT_CHECKED,
                    payload={"decision": decision_payload, "reason": reason.strip(), "request_key": request_key},
                    run_id=run_id,
                )
                return None, decision

            now = utc_now()
            reservation = BudgetReservation(
                run_id=run_id, request_key=request_key,
                estimated_input_tokens=estimated_input_tokens,
                reserved_output_tokens=reserved_output_tokens,
                estimated_cost_usd=estimated_cost_usd,
                pricing_source=pricing_source or "",
                estimated_duration_seconds=estimated_duration_seconds,
                review_round=review_round, retry=retry,
                active_parallel_reviewers=active_parallel_reviewers,
                created_at=now, updated_at=now,
            )
            body = reservation.model_dump(mode="json")
            db.execute(
                """INSERT INTO budget_reservations
                   (reservation_id,run_id,request_key,status,body_json,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?)""",
                (reservation.reservation_id, run_id, request_key, reservation.status.value,
                 canonical_json(body), now.isoformat().replace("+00:00", "Z"),
                 now.isoformat().replace("+00:00", "Z")),
            )
            self._append_audit(
                db, actor_id=actor_id, event_type=AuditEventType.BUDGET_RESERVATION_CREATED,
                payload={
                    "record_kind": "budget-reservation",
                    "record_id": reservation.reservation_id,
                    "record_sha256": record_content_hash(body),
                    "decision": decision_payload, "reason": reason.strip(),
                },
                run_id=run_id,
            )
            return reservation, decision

    def settle_budget_reservation(
        self, *, reservation_id: str, input_tokens: int, output_tokens: int,
        cost_usd: float, elapsed_seconds: float, actor_id: str, reason: str,
    ) -> tuple[BudgetUsage, list[str]]:
        """Settle one reservation and persist actual usage atomically."""
        from ..models import evaluate_budget_usage
        if not actor_id.strip() or not reason.strip():
            raise TEValidationError("BUDGET_SETTLEMENT_METADATA_REQUIRED", "Actor and reason are required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            reservation_row = db.execute(
                "SELECT body_json FROM budget_reservations WHERE reservation_id=?",
                (reservation_id,),
            ).fetchone()
            if reservation_row is None:
                raise TEValidationError("BUDGET_RESERVATION_NOT_FOUND", f"Reservation not found: {reservation_id}")
            reservation = BudgetReservation.model_validate(json.loads(reservation_row["body_json"]))
            if reservation.status != BudgetReservationStatus.RESERVED:
                raise TEValidationError("BUDGET_RESERVATION_NOT_ACTIVE", "Only RESERVED requests can be settled")
            run_row = db.execute("SELECT body_json FROM runs WHERE run_id=?", (reservation.run_id,)).fetchone()
            if run_row is None:
                raise TEValidationError("RUN_NOT_FOUND", f"Run not found: {reservation.run_id}")
            run_body = json.loads(run_row["body_json"])
            run = Run.model_validate(run_body)
            usage = record_model_call_usage(
                run.execution.usage, input_tokens=input_tokens, output_tokens=output_tokens,
                cost_usd=cost_usd, elapsed_seconds=elapsed_seconds,
                review_round=reservation.review_round, retry=reservation.retry,
                parallel_reviewers=reservation.active_parallel_reviewers,
            )
            run_body["execution"]["usage"] = usage.model_dump(mode="json")
            run_body["updated_at"] = utc_now().isoformat().replace("+00:00", "Z")
            Run.model_validate(run_body)
            db.execute(
                "UPDATE runs SET body_json=?,updated_at=? WHERE run_id=?",
                (canonical_json(run_body), run_body["updated_at"], reservation.run_id),
            )

            now = utc_now()
            reservation_body = reservation.model_dump(mode="json")
            reservation_body.update({
                "status": BudgetReservationStatus.CONSUMED.value,
                "updated_at": now.isoformat().replace("+00:00", "Z"),
                "actual_usage": ObservedModelCallUsage(
                    input_tokens=input_tokens, output_tokens=output_tokens,
                    cost_usd=cost_usd, elapsed_seconds=elapsed_seconds,
                ).model_dump(mode="json"),
            })
            settled = BudgetReservation.model_validate(reservation_body)
            settled_body = settled.model_dump(mode="json")
            db.execute(
                "UPDATE budget_reservations SET status=?,body_json=?,updated_at=? WHERE reservation_id=?",
                (settled.status.value, canonical_json(settled_body), now.isoformat().replace("+00:00", "Z"), reservation_id),
            )
            self._append_audit(
                db, actor_id=actor_id, event_type=AuditEventType.BUDGET_RESERVATION_SETTLED,
                payload={
                    "record_kind": "budget-reservation", "record_id": reservation_id,
                    "record_sha256": record_content_hash(settled_body), "reason": reason.strip(),
                }, run_id=reservation.run_id,
            )
            self._append_audit(
                db, actor_id=actor_id, event_type=AuditEventType.BUDGET_USAGE_RECORDED,
                payload={
                    "record_kind": "run", "record_id": reservation.run_id,
                    "record_sha256": record_content_hash(run_body),
                    "reason": reason.strip(), "usage": usage.model_dump(mode="json"),
                    "reservation_id": reservation_id,
                }, run_id=reservation.run_id,
            )
            return usage, evaluate_budget_usage(run.execution.budget, usage)

    def release_budget_reservation(
        self, *, reservation_id: str, actor_id: str, reason: str, not_started_confirmed: bool,
    ) -> BudgetReservation:
        """Release a reservation only after confirming that the provider request did not start."""
        if not not_started_confirmed:
            raise TEValidationError(
                "PROVIDER_NON_EXECUTION_CONFIRMATION_REQUIRED",
                "Release requires explicit confirmation that the provider request did not start or incur a charge",
            )
        if not actor_id.strip() or not reason.strip():
            raise TEValidationError("BUDGET_RELEASE_METADATA_REQUIRED", "Actor and reason are required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT body_json FROM budget_reservations WHERE reservation_id=?",
                (reservation_id,),
            ).fetchone()
            if row is None:
                raise TEValidationError("BUDGET_RESERVATION_NOT_FOUND", f"Reservation not found: {reservation_id}")
            reservation = BudgetReservation.model_validate(json.loads(row["body_json"]))
            if reservation.status != BudgetReservationStatus.RESERVED:
                raise TEValidationError("BUDGET_RESERVATION_NOT_ACTIVE", "Only RESERVED requests can be released")
            now = utc_now()
            body = reservation.model_dump(mode="json")
            body.update({
                "status": BudgetReservationStatus.RELEASED.value,
                "updated_at": now.isoformat().replace("+00:00", "Z"),
                "release_reason": reason.strip(),
            })
            released = BudgetReservation.model_validate(body)
            released_body = released.model_dump(mode="json")
            db.execute(
                "UPDATE budget_reservations SET status=?,body_json=?,updated_at=? WHERE reservation_id=?",
                (released.status.value, canonical_json(released_body), now.isoformat().replace("+00:00", "Z"), reservation_id),
            )
            self._append_audit(
                db, actor_id=actor_id, event_type=AuditEventType.BUDGET_RESERVATION_RELEASED,
                payload={
                    "record_kind": "budget-reservation", "record_id": reservation_id,
                    "record_sha256": record_content_hash(released_body),
                    "reason": reason.strip(), "not_started_confirmed": True,
                }, run_id=reservation.run_id,
            )
            return released

    def budget_usage_with_reservations(self, run_id: str) -> BudgetUsage:
        with self._connect() as db:
            row = db.execute("SELECT body_json FROM runs WHERE run_id=?", (run_id,)).fetchone()
            if row is None:
                raise TEValidationError("RUN_NOT_FOUND", f"Run not found: {run_id}")
            run = Run.model_validate(json.loads(row["body_json"]))
            return self._reserved_budget_usage(db, run)

    def list_budget_reservations(self, run_id: str, *, active_only: bool = False) -> list[dict]:
        with self._connect() as db:
            if active_only:
                rows = db.execute(
                    "SELECT body_json FROM budget_reservations WHERE run_id=? AND status=? ORDER BY created_at",
                    (run_id, BudgetReservationStatus.RESERVED.value),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT body_json FROM budget_reservations WHERE run_id=? ORDER BY created_at",
                    (run_id,),
                ).fetchall()
        return [json.loads(row["body_json"]) for row in rows]

    def transition_run(self, run_id: str, new_status: RunStatus, actor_id: str, reason: str) -> None:
        if not reason.strip():
            raise TEValidationError("TRANSITION_REASON_REQUIRED", "A reason is required for every run state transition")
        with self._connect() as db:
            row = db.execute("SELECT body_json,status FROM runs WHERE run_id=?", (run_id,)).fetchone()
            if row is None:
                raise TEValidationError("RUN_NOT_FOUND", f"Run not found: {run_id}")
            old_status = RunStatus(row["status"])
            if new_status not in RUN_TRANSITIONS[old_status]:
                raise TEValidationError("INVALID_STATE_TRANSITION", f"Transition {old_status.value} -> {new_status.value} is not allowed")
            body = json.loads(row["body_json"])
            body["status"] = new_status.value
            body["updated_at"] = utc_now().isoformat().replace("+00:00", "Z")
            body["stop_reason"] = reason if new_status in {RunStatus.PARTIAL, RunStatus.BLOCKED, RunStatus.ABORTED, RunStatus.FAILED} else None
            db.execute(
                "UPDATE runs SET status=?,body_json=?,updated_at=? WHERE run_id=?",
                (new_status.value, canonical_json(body), body["updated_at"], run_id),
            )
            self._append_audit(
                db,
                actor_id=actor_id,
                event_type=AuditEventType.RUN_STATUS_CHANGED,
                payload={
                    "from": old_status.value,
                    "to": new_status.value,
                    "reason": reason,
                    "record_kind": "run",
                    "record_id": run_id,
                    "record_sha256": record_content_hash(body),
                },
                run_id=run_id,
            )

    def review_link(self, link_id: str, reviewer_id: str, actor_id: str, rationale: str) -> None:
        """Record an explicit local-user attestation; this is not identity authentication."""
        if not reviewer_id.strip():
            raise TEValidationError("REVIEWER_ID_REQUIRED", "A reviewer label is required")
        if not rationale.strip():
            raise TEValidationError("REVIEW_RATIONALE_REQUIRED", "A rationale is required for link review")
        with self._connect() as db:
            row = db.execute(
                "SELECT run_id,body_json FROM claim_evidence_links WHERE link_id=?", (link_id,)
            ).fetchone()
            if row is None:
                raise TEValidationError("LINK_NOT_FOUND", f"Evidence link not found: {link_id}")
            body = json.loads(row["body_json"])
            current_method = body.get("review_method")
            if current_method != ReviewMethod.IMPORTED_ASSERTION.value or body.get("reviewed_at") is not None:
                raise TEValidationError(
                    "LINK_ALREADY_REVIEWED_OR_NOT_REVIEWABLE",
                    "Only an unreviewed IMPORTED_ASSERTION link can receive a local user attestation.",
                )
            reviewed_at = utc_now().isoformat().replace("+00:00", "Z")
            body.update({
                "review_method": ReviewMethod.LOCAL_USER_ATTESTATION.value,
                "reviewer_id": reviewer_id.strip(),
                "rationale": rationale.strip(),
                "reviewed_at": reviewed_at,
            })
            db.execute(
                "UPDATE claim_evidence_links SET body_json=?,review_method=?,reviewed_at=? WHERE link_id=?",
                (canonical_json(body), ReviewMethod.LOCAL_USER_ATTESTATION.value, reviewed_at, link_id),
            )
            self._append_audit(
                db,
                actor_id=actor_id,
                event_type=AuditEventType.LINK_REVIEWED,
                payload={
                    "record_kind": "link",
                    "record_id": link_id,
                    "record_sha256": record_content_hash(body),
                    "reviewer_id": reviewer_id.strip(),
                    "rationale": rationale.strip(),
                    "attestation_type": "LOCAL_USER_ATTESTATION_NOT_IDENTITY_VERIFIED",
                },
                run_id=row["run_id"],
            )

    def adjudicate_claim(self, claim_id: str, status: EvidenceStatus, actor_id: str, rationale: str) -> None:
        if status == EvidenceStatus.NOT_ASSESSED:
            raise TEValidationError("INVALID_ADJUDICATION_STATUS", "NOT_ASSESSED is an initial state, not an adjudication result")
        if not rationale.strip():
            raise TEValidationError("ADJUDICATION_RATIONALE_REQUIRED", "Claim adjudication requires a rationale")
        with self._connect() as db:
            row = db.execute("SELECT run_id,body_json FROM claims WHERE claim_id=?", (claim_id,)).fetchone()
            if row is None:
                raise TEValidationError("CLAIM_NOT_FOUND", f"Claim not found: {claim_id}")
            if status == EvidenceStatus.SUPPORTED:
                direction = EvidenceDirection.SUPPORTS.value
                found = db.execute(
                    """SELECT 1 FROM claim_evidence_links
                       WHERE claim_id=? AND direction=? AND entailment_assessment='FULL' AND scope_match='MATCH'
                         AND review_method='LOCAL_USER_ATTESTATION' AND reviewed_at IS NOT NULL
                       LIMIT 1""",
                    (claim_id, direction),
                ).fetchone()
                if not found:
                    raise TEValidationError("SUPPORTING_LINK_REQUIRED", "SUPPORTED requires a SUPPORTS link with FULL entailment, MATCH scope and completed local user attestation")
            if status == EvidenceStatus.PARTIALLY_SUPPORTED:
                found = db.execute(
                    """SELECT 1 FROM claim_evidence_links
                       WHERE claim_id=? AND direction=? AND entailment_assessment IN ('FULL','PARTIAL')
                       AND scope_match IN ('MATCH','PARTIAL')
                       AND review_method='LOCAL_USER_ATTESTATION' AND reviewed_at IS NOT NULL
                       LIMIT 1""",
                    (claim_id, EvidenceDirection.SUPPORTS.value),
                ).fetchone()
                if not found:
                    raise TEValidationError("PARTIAL_SUPPORT_LINK_REQUIRED", "PARTIALLY_SUPPORTED requires a locally attested SUPPORTS link with partial or full entailment and matching scope")
            if status == EvidenceStatus.CONTRADICTED:
                found = db.execute(
                    """SELECT 1 FROM claim_evidence_links
                       WHERE claim_id=? AND direction=? AND entailment_assessment='FULL' AND scope_match='MATCH'
                         AND review_method='LOCAL_USER_ATTESTATION' AND reviewed_at IS NOT NULL
                       LIMIT 1""",
                    (claim_id, EvidenceDirection.CHALLENGES.value),
                ).fetchone()
                if not found:
                    raise TEValidationError("CHALLENGING_LINK_REQUIRED", "CONTRADICTED requires a locally attested CHALLENGES link with FULL entailment and MATCH scope")
            body = json.loads(row["body_json"])
            old_status = body["evidence_status"]
            if old_status == status.value:
                raise TEValidationError("UNCHANGED_CLAIM_STATUS", "Claim already has the requested evidence status")
            body["evidence_status"] = status.value
            body["status_rationale"] = rationale
            body["updated_at"] = utc_now().isoformat().replace("+00:00", "Z")
            db.execute(
                "UPDATE claims SET body_json=?,updated_at=? WHERE claim_id=?",
                (canonical_json(body), body["updated_at"], claim_id),
            )
            self._append_audit(
                db,
                actor_id=actor_id,
                event_type=AuditEventType.CLAIM_STATUS_CHANGED,
                payload={
                    "claim_id": claim_id,
                    "from": old_status,
                    "to": status.value,
                    "rationale": rationale,
                    "record_kind": "claim",
                    "record_id": claim_id,
                    "record_sha256": record_content_hash(body),
                },
                run_id=row["run_id"],
            )
