"""Audit-chain and controlled export operations."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..models import AuditEvent, AuditEventType, StrictRecord, ZERO_HASH, new_id, utc_now
from ..validators import TEValidationError
from .base import canonical_json, record_content_hash, _record_table


class AuditMixin:
    def _append_audit(
        self,
        db: sqlite3.Connection,
        *,
        actor_id: str,
        event_type: AuditEventType,
        payload: dict[str, Any],
        run_id: str | None,
    ) -> AuditEvent:
        previous = db.execute(
            "SELECT sequence,event_hash FROM audit_events ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        sequence = (previous["sequence"] + 1) if previous else 1
        previous_hash = previous["event_hash"] if previous else ZERO_HASH
        occurred_at = utc_now()
        event_data = {
            "sequence": sequence,
            "event_id": new_id("event"),
            "run_id": run_id,
            "actor_id": actor_id,
            "event_type": event_type.value,
            "occurred_at": occurred_at.isoformat().replace("+00:00", "Z"),
            "payload": payload,
            "previous_hash": previous_hash,
        }
        event_hash = hashlib.sha256(canonical_json(event_data).encode("utf-8")).hexdigest()
        event = AuditEvent(**event_data, event_hash=event_hash)
        db.execute(
            """INSERT INTO audit_events
               (sequence,event_id,run_id,actor_id,event_type,occurred_at,payload_json,previous_hash,event_hash)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (
                event.sequence, event.event_id, event.run_id, event.actor_id,
                event.event_type.value, event.occurred_at.isoformat(),
                canonical_json(event.payload), event.previous_hash, event.event_hash,
            ),
        )
        return event

    def append_event(
        self,
        actor_id: str,
        event_type: AuditEventType,
        payload: dict[str, Any],
        run_id: str | None = None,
    ) -> AuditEvent:
        with self._connect() as db:
            return self._append_audit(db, actor_id=actor_id, event_type=event_type, payload=payload, run_id=run_id)

    def audit_events(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM audit_events ORDER BY sequence").fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def _normalized_timestamp(value: str | None) -> str | None:
        if value is None:
            return None
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed.astimezone(timezone.utc).isoformat()

    def verify_audit_chain(self) -> tuple[bool, str]:
        record_tables = {
            "run": ("runs", "run_id"),
            "claim": ("claims", "claim_id"),
            "evidence": ("evidence", "evidence_id"),
            "link": ("claim_evidence_links", "link_id"),
            "check": ("checks", "check_id"),
            "evaluation-case": ("evaluation_cases", "case_id"),
            "evaluation-matrix": ("evaluation_matrices", "matrix_id"),
            "evaluation-result": ("evaluation_results", "result_id"),
            "budget-reservation": ("budget_reservations", "reservation_id"),
        }
        indexed_fields = {
            "run": ("status", "created_at", "updated_at"),
            "claim": ("run_id", "created_at", "updated_at"),
            "evidence": ("run_id", "created_at"),
            "link": ("run_id", "claim_id", "evidence_id", "direction", "entailment_assessment", "scope_match", "review_method", "reviewed_at", "created_at"),
            "check": ("run_id", "subject_type", "subject_id", "performed_at"),
            "evaluation-case": ("language", "created_at"),
            "evaluation-matrix": ("created_at",),
            "evaluation-result": ("case_id", "language", "condition", "trial", "run_id", "created_at"),
            "budget-reservation": ("run_id", "request_key", "status", "created_at", "updated_at"),
        }
        latest_record_hashes: dict[tuple[str, str], str] = {}
        previous_hash = ZERO_HASH
        expected_sequence = 1
        with self._connect() as db:
            events = db.execute("SELECT * FROM audit_events ORDER BY sequence").fetchall()
            for row in events:
                if row["sequence"] != expected_sequence:
                    return False, f"sequence gap at event {row['sequence']}"
                if row["previous_hash"] != previous_hash:
                    return False, f"previous hash mismatch at sequence {row['sequence']}"
                try:
                    payload = json.loads(row["payload_json"])
                except (TypeError, json.JSONDecodeError):
                    return False, f"invalid payload JSON at sequence {row['sequence']}"
                event_data = {
                    "sequence": row["sequence"],
                    "event_id": row["event_id"],
                    "run_id": row["run_id"],
                    "actor_id": row["actor_id"],
                    "event_type": row["event_type"],
                    "occurred_at": row["occurred_at"].replace("+00:00", "Z"),
                    "payload": payload,
                    "previous_hash": row["previous_hash"],
                }
                digest = hashlib.sha256(canonical_json(event_data).encode("utf-8")).hexdigest()
                if digest != row["event_hash"]:
                    return False, f"event hash mismatch at sequence {row['sequence']}"
                kind = payload.get("record_kind")
                identifier = payload.get("record_id")
                content_hash = payload.get("record_sha256")
                if kind and identifier and content_hash:
                    if kind not in record_tables:
                        return False, f"unknown record kind in audit event at sequence {row['sequence']}"
                    latest_record_hashes[(kind, identifier)] = content_hash
                previous_hash = row["event_hash"]
                expected_sequence += 1

            # Every stored workflow row must have a corresponding audited creation/update event.
            # This detects direct inserts that bypass the repository methods.
            for kind, (table, id_column) in record_tables.items():
                if kind == "evaluation-case":
                    rows = db.execute("SELECT case_id,language FROM evaluation_cases").fetchall()
                    actual_keys = {f"{row['case_id']}:{row['language']}" for row in rows}
                else:
                    rows = db.execute(f"SELECT {id_column} FROM {table}").fetchall()
                    actual_keys = {str(row[id_column]) for row in rows}
                audited_keys = {identifier for audited_kind, identifier in latest_record_hashes if audited_kind == kind}
                untracked = actual_keys - audited_keys
                if untracked:
                    return False, f"stored record lacks audit coverage: {kind}:{sorted(untracked)[0]}"
                missing_rows = audited_keys - actual_keys
                if missing_rows:
                    return False, f"audited record is missing: {kind}:{sorted(missing_rows)[0]}"

            for (kind, identifier), expected_hash in latest_record_hashes.items():
                table, id_column = record_tables[kind]
                if kind == "evaluation-case":
                    if ":" not in identifier:
                        return False, f"invalid evaluation-case key in audit trail: {identifier}"
                    case_id, language = identifier.rsplit(":", 1)
                    current = db.execute(
                        f"SELECT * FROM {table} WHERE case_id=? AND language=?",
                        (case_id, language),
                    ).fetchone()
                else:
                    current = db.execute(
                        f"SELECT * FROM {table} WHERE {id_column}=?",
                        (identifier,),
                    ).fetchone()
                if current is None:
                    return False, f"audited record is missing: {kind}:{identifier}"
                try:
                    body = json.loads(current["body_json"])
                except (TypeError, json.JSONDecodeError):
                    return False, f"invalid record JSON: {kind}:{identifier}"
                actual_hash = record_content_hash(body)
                if actual_hash != expected_hash:
                    return False, f"record hash mismatch: {kind}:{identifier}"
                for column in indexed_fields[kind]:
                    indexed_value = current[column]
                    body_value = body.get(column)
                    if column.endswith("_at") or column in {"created_at", "updated_at", "performed_at"}:
                        indexed_value = self._normalized_timestamp(indexed_value)
                        body_value = self._normalized_timestamp(body_value)
                    if indexed_value != body_value:
                        return False, f"indexed {column} mismatch: {kind}:{identifier}"

        return True, (
            f"verified {len(events)} audit event(s) and "
            f"{len(latest_record_hashes)} current record integrity reference(s)"
        )

    def export_jsonl(
        self,
        kind: str,
        output_path: str | Path,
        *,
        include_private: bool = False,
        include_sensitive: bool = False,
    ) -> int:
        table = _record_table(kind)
        order_columns = {
            "run": "rowid", "claim": "rowid", "evidence": "rowid", "link": "rowid",
            "check": "rowid", "evaluation-case": "case_id, language", "evaluation-matrix": "rowid",
            "evaluation-result": "rowid",
        }
        with self._connect() as db:
            rows = db.execute(f"SELECT body_json FROM {table} ORDER BY {order_columns[kind]}").fetchall()
        records = [json.loads(row["body_json"]) for row in rows]
        if kind == "evaluation-case" and not include_private:
            hidden = [r for r in records if r.get("visibility") == "PRIVATE_HELD_OUT"]
            if hidden:
                raise TEValidationError(
                    "PRIVATE_CASE_EXPORT_BLOCKED",
                    "Export includes PRIVATE_HELD_OUT cases; pass --include-private only to an authorized local destination",
                )
        if kind == "evidence" and not include_sensitive:
            sensitive = [r for r in records if r.get("data_classification", "PUBLIC") != "PUBLIC"]
            if sensitive:
                raise TEValidationError(
                    "SENSITIVE_EVIDENCE_EXPORT_BLOCKED",
                    "Export includes non-public evidence; pass --include-sensitive only to an authorized local destination",
                )
        target = Path(output_path).expanduser().absolute()
        if target.is_symlink():
            raise TEValidationError("EXPORT_SYMLINK_NOT_ALLOWED", "Export destination must not be a symbolic link")
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(target.suffix + ".tmp")
        if temp.is_symlink():
            raise TEValidationError("EXPORT_TEMP_SYMLINK_NOT_ALLOWED", "Export temporary path must not be a symbolic link")
        try:
            with temp.open("w", encoding="utf-8") as handle:
                for record in records:
                    handle.write(canonical_json(record) + "\n")
            if os.name == "posix":
                os.chmod(temp, 0o600)
            temp.replace(target)
        except OSError as exc:
            temp.unlink(missing_ok=True)
            raise TEValidationError("EXPORT_FAILED", str(exc)) from exc
        return len(records)