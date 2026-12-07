"""Single-user SQLite repository with append-only, hash-chained audit events."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from ..models import (
    AuditEvent,
    AuditEventType,
    Check,
    Claim,
    ClaimEvidenceLink,
    Evidence,
    EvidenceDirection,
    EvidenceStatus,
    EvaluationCase,
    EvaluationMatrix,
    EvaluationResult,
    Run,
    RunStatus,
    StrictRecord,
    new_id,
    record_id,
    utc_now,
    ZERO_HASH,
)
from ..validators import TEValidationError

DB_SCHEMA_VERSION = "1.3.0"
RUN_TRANSITIONS: dict[RunStatus, set[RunStatus]] = {
    RunStatus.CREATED: {RunStatus.INTAKE_VALIDATED, RunStatus.BLOCKED, RunStatus.ABORTED, RunStatus.FAILED},
    RunStatus.INTAKE_VALIDATED: {RunStatus.CLAIMS_REGISTERED, RunStatus.BLOCKED, RunStatus.ABORTED, RunStatus.FAILED},
    RunStatus.CLAIMS_REGISTERED: {RunStatus.EVIDENCE_COLLECTED, RunStatus.CHECKS_RUNNING, RunStatus.PARTIAL, RunStatus.BLOCKED, RunStatus.ABORTED, RunStatus.FAILED},
    RunStatus.EVIDENCE_COLLECTED: {RunStatus.CHECKS_RUNNING, RunStatus.ADJUDICATED, RunStatus.PARTIAL, RunStatus.BLOCKED, RunStatus.ABORTED, RunStatus.FAILED},
    RunStatus.CHECKS_RUNNING: {RunStatus.ADJUDICATED, RunStatus.AWAITING_APPROVAL, RunStatus.PARTIAL, RunStatus.BLOCKED, RunStatus.FAILED},
    RunStatus.AWAITING_APPROVAL: {RunStatus.CHECKS_RUNNING, RunStatus.ADJUDICATED, RunStatus.BLOCKED, RunStatus.ABORTED},
    RunStatus.PARTIAL: {RunStatus.EVIDENCE_COLLECTED, RunStatus.CHECKS_RUNNING, RunStatus.ADJUDICATED, RunStatus.ABORTED, RunStatus.FAILED},
    RunStatus.ADJUDICATED: {RunStatus.REPORTED},
    RunStatus.REPORTED: set(),
    RunStatus.BLOCKED: set(),
    RunStatus.ABORTED: set(),
    RunStatus.FAILED: set(),
}


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def record_content_hash(body: dict[str, Any]) -> str:
    """Return a stable SHA-256 digest for a canonical record body."""
    return hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()


def _record_table(kind: str) -> str:
    mapping = {
        "run": "runs",
        "claim": "claims",
        "evidence": "evidence",
        "link": "claim_evidence_links",
        "check": "checks",
        "evaluation-case": "evaluation_cases",
        "evaluation-matrix": "evaluation_matrices",
        "evaluation-result": "evaluation_results",
    }
    try:
        return mapping[kind]
    except KeyError as exc:
        raise TEValidationError("UNKNOWN_RECORD_KIND", f"Unsupported record kind: {kind}") from exc


class SQLiteStoreBase:
    """Local, single-user persistence. Not intended for network/multi-user access."""

    def __init__(self, database_path: str | Path):
        self.path = Path(database_path).expanduser().absolute()
        if self.path.name in {"", ".", ".."}:
            raise TEValidationError("INVALID_DATABASE_PATH", "Database path must name a file")

    @contextmanager
    def _connect(self, *, create: bool = False) -> Iterator[sqlite3.Connection]:
        if create:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.is_symlink():
            raise TEValidationError("DATABASE_SYMLINK_NOT_ALLOWED", "Database path must not be a symbolic link")
        if create and not self.path.exists():
            flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            try:
                descriptor = os.open(self.path, flags, 0o600)
                os.close(descriptor)
            except FileExistsError:
                pass
        if not self.path.exists():
            raise TEValidationError("DATABASE_NOT_INITIALIZED", f"Database does not exist: {self.path}; run 'truth-engine init' first")
        if not self.path.is_file():
            raise TEValidationError("INVALID_DATABASE_PATH", "Database path must refer to a regular file")
        if os.name == "posix":
            try:
                os.chmod(self.path, 0o600)
            except OSError as exc:
                raise TEValidationError("DATABASE_PERMISSION_FAILED", str(exc)) from exc
        connection_uri = self.path.as_uri() + "?mode=rw"
        connection = sqlite3.connect(connection_uri, uri=True, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = DELETE")
        connection.execute("PRAGMA synchronous = FULL")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        schema = """
        CREATE TABLE IF NOT EXISTS metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            status TEXT NOT NULL,
            body_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS claims (
            claim_id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE RESTRICT,
            body_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS evidence (
            evidence_id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE RESTRICT,
            body_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS claim_evidence_links (
            link_id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE RESTRICT,
            claim_id TEXT NOT NULL REFERENCES claims(claim_id) ON DELETE RESTRICT,
            evidence_id TEXT NOT NULL REFERENCES evidence(evidence_id) ON DELETE RESTRICT,
            body_json TEXT NOT NULL,
            direction TEXT NOT NULL,
            entailment_assessment TEXT NOT NULL,
            scope_match TEXT NOT NULL,
            review_method TEXT NOT NULL,
            reviewed_at TEXT,
            created_at TEXT NOT NULL,
            UNIQUE(claim_id, evidence_id, link_id)
        );
        CREATE TABLE IF NOT EXISTS checks (
            check_id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE RESTRICT,
            subject_type TEXT NOT NULL,
            subject_id TEXT NOT NULL,
            body_json TEXT NOT NULL,
            performed_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS evaluation_cases (
            case_id TEXT NOT NULL,
            language TEXT NOT NULL,
            body_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY(case_id, language)
        );
        CREATE TABLE IF NOT EXISTS evaluation_matrices (
            matrix_id TEXT PRIMARY KEY,
            body_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS evaluation_results (
            result_id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            language TEXT NOT NULL,
            condition TEXT NOT NULL,
            trial INTEGER NOT NULL,
            run_id TEXT REFERENCES runs(run_id) ON DELETE RESTRICT,
            body_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(case_id, language) REFERENCES evaluation_cases(case_id, language) ON DELETE RESTRICT,
            UNIQUE(case_id, language, condition, trial)
        );
        CREATE TABLE IF NOT EXISTS budget_reservations (
            reservation_id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE RESTRICT,
            request_key TEXT NOT NULL,
            status TEXT NOT NULL,
            body_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(run_id, request_key)
        );
        CREATE INDEX IF NOT EXISTS idx_budget_reservations_run_status
            ON budget_reservations(run_id, status);
        CREATE TABLE IF NOT EXISTS audit_events (
            sequence INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT NOT NULL UNIQUE,
            run_id TEXT REFERENCES runs(run_id) ON DELETE RESTRICT,
            actor_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            occurred_at TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            previous_hash TEXT NOT NULL,
            event_hash TEXT NOT NULL UNIQUE
        );
        CREATE INDEX IF NOT EXISTS idx_claims_run ON claims(run_id);
        CREATE INDEX IF NOT EXISTS idx_evidence_run ON evidence(run_id);
        CREATE INDEX IF NOT EXISTS idx_checks_run ON checks(run_id);
        CREATE INDEX IF NOT EXISTS idx_audit_run ON audit_events(run_id, sequence);
        CREATE TRIGGER IF NOT EXISTS audit_no_update
        BEFORE UPDATE ON audit_events BEGIN
            SELECT RAISE(ABORT, 'audit_events are append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS audit_no_delete
        BEFORE DELETE ON audit_events BEGIN
            SELECT RAISE(ABORT, 'audit_events are append-only');
        END;
        """
        with self._connect(create=True) as db:
            existing_tables = {
                row["name"] for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            }
            metadata_exists = "metadata" in existing_tables
            version_row = None
            if metadata_exists:
                version_row = db.execute(
                    "SELECT value FROM metadata WHERE key='db_schema_version'"
                ).fetchone()
            if existing_tables and version_row is None:
                raise TEValidationError(
                    "DB_SCHEMA_VERSION_MISSING",
                    "Existing database has application tables but no schema version; refusing to label it as current automatically.",
                )
            if version_row is not None and version_row["value"] not in {"1.0.0", "1.1.0", "1.2.0", DB_SCHEMA_VERSION}:
                raise TEValidationError(
                    "DB_SCHEMA_VERSION_MISMATCH",
                    f"Database schema is {version_row['value']}; this build supports {DB_SCHEMA_VERSION}. Back up before using a migration tool.",
                )
            # Keep DDL and data migrations inside the same transaction.
            db.executescript("BEGIN IMMEDIATE;\n" + schema)
            row = db.execute("SELECT value FROM metadata WHERE key='db_schema_version'").fetchone()
            if row is None:
                db.execute("INSERT INTO metadata(key,value) VALUES('db_schema_version',?)", (DB_SCHEMA_VERSION,))
            else:
                current_version = row["value"]
                if current_version == "1.0.0":
                    self._migrate_1_0_0_to_1_1_0(db)
                    db.execute("UPDATE metadata SET value='1.1.0' WHERE key='db_schema_version'")
                    current_version = "1.1.0"
                if current_version == "1.1.0":
                    self._migrate_1_1_0_to_1_2_0(db)
                    db.execute("UPDATE metadata SET value=? WHERE key='db_schema_version'", (DB_SCHEMA_VERSION,))
                    current_version = DB_SCHEMA_VERSION
                if current_version == "1.2.0":
                    self._migrate_1_2_0_to_1_3_0(db)
                    db.execute("UPDATE metadata SET value=? WHERE key='db_schema_version'", (DB_SCHEMA_VERSION,))
                    current_version = DB_SCHEMA_VERSION
                if current_version != DB_SCHEMA_VERSION:
                    raise TEValidationError(
                        "DB_SCHEMA_VERSION_MISMATCH",
                        f"Database schema is {current_version}; this build supports {DB_SCHEMA_VERSION}. Back up before using a migration tool.",
                    )
        self._secure_file_permissions()

    @staticmethod
    def _migrate_1_0_0_to_1_1_0(db: sqlite3.Connection) -> None:
        """Add queryable evidence-link adjudication columns to an early MVP database."""
        existing = {row["name"] for row in db.execute("PRAGMA table_info(claim_evidence_links)").fetchall()}
        additions = {
            "direction": "TEXT NOT NULL DEFAULT 'NEUTRAL'",
            "entailment_assessment": "TEXT NOT NULL DEFAULT 'NOT_ASSESSED'",
            "scope_match": "TEXT NOT NULL DEFAULT 'NOT_ASSESSED'",
        }
        for name, definition in additions.items():
            if name not in existing:
                db.execute(f"ALTER TABLE claim_evidence_links ADD COLUMN {name} {definition}")
        rows = db.execute("SELECT link_id, body_json FROM claim_evidence_links").fetchall()
        for row in rows:
            body = json.loads(row["body_json"])
            db.execute(
                "UPDATE claim_evidence_links SET direction=?, entailment_assessment=?, scope_match=? WHERE link_id=?",
                (
                    body.get("direction", "NEUTRAL"),
                    body.get("entailment_assessment", "NOT_ASSESSED"),
                    body.get("scope_match", "NOT_ASSESSED"),
                    row["link_id"],
                ),
            )

    @staticmethod
    def _migrate_1_1_0_to_1_2_0(db: sqlite3.Connection) -> None:
        """Expose review provenance in queryable link columns for adjudication."""
        existing = {row["name"] for row in db.execute("PRAGMA table_info(claim_evidence_links)").fetchall()}
        additions = {
            "review_method": "TEXT NOT NULL DEFAULT 'MODEL_PROPOSAL'",
            "reviewed_at": "TEXT",
        }
        for name, definition in additions.items():
            if name not in existing:
                db.execute(f"ALTER TABLE claim_evidence_links ADD COLUMN {name} {definition}")
        rows = db.execute("SELECT link_id, body_json FROM claim_evidence_links").fetchall()
        for row in rows:
            body = json.loads(row["body_json"])
            reviewed_at = body.get("reviewed_at")
            db.execute(
                "UPDATE claim_evidence_links SET review_method=?, reviewed_at=? WHERE link_id=?",
                (body.get("review_method", "MODEL_PROPOSAL"), reviewed_at, row["link_id"]),
            )

    @staticmethod
    def _migrate_1_2_0_to_1_3_0(db: sqlite3.Connection) -> None:
        """Add atomic per-request budget reservations without changing existing run data."""
        db.execute(
            """CREATE TABLE IF NOT EXISTS budget_reservations (
                reservation_id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE RESTRICT,
                request_key TEXT NOT NULL,
                status TEXT NOT NULL,
                body_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(run_id, request_key)
            )"""
        )
        db.execute(
            "CREATE INDEX IF NOT EXISTS idx_budget_reservations_run_status ON budget_reservations(run_id, status)"
        )

    def _secure_file_permissions(self) -> None:
        if os.name == "posix" and self.path.exists():
            try:
                os.chmod(self.path, 0o600)
            except OSError as exc:
                raise TEValidationError("DATABASE_PERMISSION_FAILED", str(exc)) from exc
