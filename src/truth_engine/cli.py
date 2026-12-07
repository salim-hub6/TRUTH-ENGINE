"""Command-line interface for offline TRUTH ENGINE v5.0 MVP workflows."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import timezone
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from . import __version__

from .models import (
    Check,
    ClaimEvidenceLink,
    Evidence,
    EvaluationCase,
    EvaluationResult,
    CheckOrigin,
    ReviewMethod,
    AuthenticityStatus,
    FreshnessStatus,
    EvaluationState,
    ExecutionBudget,
    ExecutionContext,
    CapabilitySnapshot, CapabilityState, ModelCallLevel,
    ExecutionMode,
    EvidenceStatus,
    RECORD_MODELS,
    SCHEMA_MODELS,
    RiskLevel,
    Run,
    ModelContext,
    RunStatus,
    TaskContext,
    TaskType,
    select_execution_mode,
    default_execution_budget,
    utc_now,
)
from .storage import SQLiteStore
from .validators import (
    TEValidationError,
    load_adjudicated_results,
    load_record,
    read_jsonl,
    summarize_results,
    validate_jsonl,
    validate_matrix_csv,
    write_summary_csv,
)

EXIT_OK = 0
EXIT_INPUT = 2
EXIT_VALIDATION = 3
EXIT_STORAGE = 4
EXIT_INTEGRITY = 5
DEFAULT_DB = Path(".truth-engine/truth-engine.sqlite3")


def _emit(value: Any, as_json: bool = False) -> None:
    if as_json:
        print(json.dumps(value, ensure_ascii=False, indent=2, default=str))
    elif isinstance(value, (dict, list)):
        print(json.dumps(value, ensure_ascii=False, indent=2, default=str))
    else:
        print(value)


def _store(args: argparse.Namespace, initialize: bool = False) -> SQLiteStore:
    store = SQLiteStore(args.db)
    if initialize:
        store.initialize()
    return store


def cmd_init(args: argparse.Namespace) -> int:
    store = _store(args, initialize=True)
    _emit({"status": "initialized", "database": str(store.path)})
    return EXIT_OK


def cmd_validate(args: argparse.Namespace) -> int:
    path = Path(args.input)
    issues = validate_jsonl(path, args.kind)
    if issues:
        _emit({"valid": False, "issue_count": len(issues), "issues": [x.as_dict() for x in issues]}, True)
        return EXIT_VALIDATION
    records = read_jsonl(path)
    _emit({"valid": True, "record_kind": args.kind, "record_count": len(records)})
    return EXIT_OK


def cmd_import(args: argparse.Namespace) -> int:
    store = _store(args, initialize=False)
    payloads = read_jsonl(Path(args.input))
    if not payloads:
        raise TEValidationError("EMPTY_INPUT", "Input contains no records")
    records = []
    for line_number, payload in enumerate(payloads, start=1):
        record = load_record(args.kind, payload)
        if isinstance(record, Check) and record.origin != CheckOrigin.IMPORTED:
            raise TEValidationError(
                "UNTRUSTED_CHECK_PROVENANCE",
                f"Line {line_number}: imported checks must use origin=IMPORTED; claimed execution provenance is not trusted",
            )
        if isinstance(record, ClaimEvidenceLink) and (
            record.review_method != ReviewMethod.IMPORTED_ASSERTION
            or record.reviewer_id is not None
            or record.reviewed_at is not None
        ):
            raise TEValidationError(
                "UNTRUSTED_LINK_REVIEW_PROVENANCE",
                f"Line {line_number}: imported links cannot claim human, expert, model, or system review; use review_method=IMPORTED_ASSERTION",
            )
        if isinstance(record, Evidence) and (
            record.authenticity_status != AuthenticityStatus.NOT_CHECKED
            or record.freshness_status != FreshnessStatus.NOT_ASSESSED
        ):
            raise TEValidationError(
                "UNTRUSTED_EVIDENCE_ASSESSMENT",
                f"Line {line_number}: imported evidence cannot claim verified authenticity or freshness",
            )
        if isinstance(record, EvaluationCase) and (
            record.review_status != "DRAFT" or record.reviewed_by or record.reviewed_at
        ):
            raise TEValidationError(
                "UNTRUSTED_CASE_REVIEW_PROVENANCE",
                f"Line {line_number}: imported evaluation cases must be DRAFT and cannot claim reviewer approval",
            )
        if isinstance(record, EvaluationResult) and record.state != EvaluationState.UNSCORED:
            raise TEValidationError(
                "UNTRUSTED_EVALUATION_PROVENANCE",
                f"Line {line_number}: imported evaluation results must be UNSCORED",
            )
        records.append((args.kind, record))
    store.save_records(records, actor_id=args.actor)
    imported = len(records)
    _emit({"imported": imported, "record_kind": args.kind, "database": str(store.path)})
    return EXIT_OK


def cmd_list(args: argparse.Namespace) -> int:
    store = _store(args, initialize=False)
    _emit(store.list_records(args.kind, limit=args.limit), args.json)
    return EXIT_OK


def cmd_show(args: argparse.Namespace) -> int:
    store = _store(args, initialize=False)
    value = store.get_record(args.kind, args.id, language=args.language)
    if value is None:
        _emit({"found": False, "kind": args.kind, "id": args.id}, True)
        return EXIT_INPUT
    _emit(value, True)
    return EXIT_OK


def cmd_export(args: argparse.Namespace) -> int:
    store = _store(args, initialize=False)
    count = store.export_jsonl(
        args.kind,
        args.output,
        include_private=args.include_private,
        include_sensitive=args.include_sensitive,
    )
    _emit({"exported": count, "kind": args.kind, "output": str(Path(args.output).resolve())})
    return EXIT_OK


def cmd_run_create(args: argparse.Namespace) -> int:
    store = _store(args, initialize=False)
    now = utc_now()
    task = TaskContext(
        task_type=TaskType(args.task_type),
        user_language=args.language,
        output_language=args.output_language or args.language,
        risk_level=RiskLevel(args.risk),
        current_information_required=args.current_information_required,
        high_impact_domain=args.high_impact_domain,
        source_conflict_detected=args.source_conflict_detected,
        evidence_insufficient=args.evidence_insufficient,
    )
    minimum_mode, mode_reason = select_execution_mode(task)
    requested_mode = minimum_mode if args.mode == "AUTO" else ExecutionMode(args.mode)
    mode_order = {ExecutionMode.FAST: 0, ExecutionMode.STANDARD: 1, ExecutionMode.DEEP: 2}
    if mode_order[requested_mode] < mode_order[minimum_mode]:
        raise TEValidationError(
            "UNSAFE_MODE_DOWNGRADE",
            f"{minimum_mode.value} is required by the task metadata; {requested_mode.value} would lower the required review level",
        )
    round_limit = {ExecutionMode.FAST: 0, ExecutionMode.STANDARD: 1, ExecutionMode.DEEP: 4}[requested_mode]
    review_rounds = round_limit if args.max_review_rounds is None else args.max_review_rounds
    if review_rounds > round_limit:
        raise TEValidationError(
            "REVIEW_ROUND_LIMIT_EXCEEDED",
            f"{requested_mode.value} mode permits at most {round_limit} review round(s)",
        )
    budget_values = default_execution_budget(requested_mode).model_dump()
    budget_overrides = {
        "max_model_calls": args.max_model_calls,
        "max_tool_calls": args.max_tool_calls,
        "max_wall_seconds": args.max_wall_seconds,
        "max_call_seconds": args.max_call_seconds,
        "max_input_tokens": args.max_input_tokens,
        "max_output_tokens": args.max_output_tokens,
        "max_total_tokens": args.max_total_tokens,
        "max_cost_usd": args.max_cost_usd,
        "max_retries": args.max_retries,
        "max_parallel_reviewers": args.max_parallel_reviewers,
    }
    budget_values["max_review_rounds"] = review_rounds
    budget_values.update({key: value for key, value in budget_overrides.items() if value is not None})
    budget = ExecutionBudget.model_validate(budget_values)
    rationale = mode_reason if requested_mode == minimum_mode else f"User raised mode from {minimum_mode.value} to {requested_mode.value}; higher review depth retained."
    capabilities = CapabilitySnapshot(
        model_calls=ModelCallLevel(args.model_calls),
        separate_contexts=CapabilityState(args.separate_contexts),
        distinct_model_instances=CapabilityState(args.distinct_model_instances),
        distinct_agent_instances=CapabilityState(args.distinct_agent_instances),
    )
    run = Run(
        created_at=now,
        updated_at=now,
        project_id=args.project,
        protocol_version=args.protocol_version,
        task=task,
        model=ModelContext(provider=args.provider, requested_model=args.requested_model),
        execution=ExecutionContext(
            capability_snapshot=capabilities,
            mode=requested_mode,
            mode_selection_rationale=rationale,
            budget=budget,
        ),
    )
    store.save_record("run", run, actor_id=args.actor)
    _emit({
        "created": True,
        "run_id": run.run_id,
        "status": run.status.value,
        "execution_mode": run.execution.mode.value,
        "mode_selection_rationale": run.execution.mode_selection_rationale,
        "budget": run.execution.budget.model_dump(mode="json"),
        "usage": run.execution.usage.model_dump(mode="json"),
    }, True)
    return EXIT_OK



def cmd_run_transition(args: argparse.Namespace) -> int:
    store = _store(args, initialize=False)
    store.transition_run(args.run_id, RunStatus(args.status), args.actor, args.reason)
    _emit({"run_id": args.run_id, "status": args.status, "transitioned": True}, True)
    return EXIT_OK


def cmd_link_review(args: argparse.Namespace) -> int:
    store = _store(args, initialize=False)
    store.review_link(args.link_id, args.reviewer_id, args.actor, args.rationale)
    _emit({
        "link_id": args.link_id,
        "review_method": ReviewMethod.LOCAL_USER_ATTESTATION.value,
        "reviewed": True,
        "identity_authenticated": False,
        "warning": "This is a local user attestation, not external identity verification or independent expert authentication.",
    }, True)
    return EXIT_OK


def cmd_claim_adjudicate(args: argparse.Namespace) -> int:
    store = _store(args, initialize=False)
    store.adjudicate_claim(args.claim_id, EvidenceStatus(args.status), args.actor, args.rationale)
    _emit({"claim_id": args.claim_id, "evidence_status": args.status, "adjudicated": True}, True)
    return EXIT_OK


def cmd_audit_verify(args: argparse.Namespace) -> int:
    store = _store(args, initialize=False)
    valid, message = store.verify_audit_chain()
    _emit({"valid": valid, "message": message}, True)
    return EXIT_OK if valid else EXIT_INTEGRITY


def cmd_audit_list(args: argparse.Namespace) -> int:
    store = _store(args, initialize=False)
    _emit(store.audit_events(), True)
    return EXIT_OK


def cmd_matrix_validate(args: argparse.Namespace) -> int:
    expected = set(args.expected_condition) if args.expected_condition else None
    cases = set(args.expected_case_id) if args.expected_case_id else None
    languages = set(args.expected_language) if args.expected_language else None
    if args.expected_cases_file:
        expected_records = read_jsonl(Path(args.expected_cases_file))
        file_case_ids = {str(record["case_id"]) for record in expected_records}
        file_languages = {str(record.get("language", "en")) for record in expected_records}
        cases = file_case_ids if cases is None else cases | file_case_ids
        languages = file_languages if languages is None else languages | file_languages
    trials = set(args.expected_trial) if args.expected_trial else None
    issues = validate_matrix_csv(
        Path(args.input),
        expected_conditions=expected,
        expected_case_ids=cases,
        expected_languages=languages,
        expected_trials=trials,
    )
    _emit({"valid": not issues, "issues": [x.as_dict() for x in issues]}, True)
    return EXIT_OK if not issues else EXIT_VALIDATION


def cmd_evaluate_summarize(args: argparse.Namespace) -> int:
    rows = load_adjudicated_results(Path(args.input))
    summary = summarize_results(rows)
    write_summary_csv(Path(args.output), summary)
    _emit({"input_rows": len(rows), "summary_groups": len(summary), "output": str(Path(args.output).resolve())})
    return EXIT_OK


def cmd_schemas_export(args: argparse.Namespace) -> int:
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    for kind, model in SCHEMA_MODELS.items():
        filename = kind.replace("-", "_") + ".schema.json"
        (output_dir / filename).write_text(
            json.dumps(model.model_json_schema(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    _emit({"exported_schemas": len(SCHEMA_MODELS), "directory": str(output_dir)})
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    from .cli_parser import build_parser

    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except TEValidationError as exc:
        _emit({"error": exc.code, "message": exc.message}, True)
        storage_errors = {
            "DATABASE_NOT_INITIALIZED",
            "DB_SCHEMA_VERSION_MISSING",
            "DB_SCHEMA_VERSION_MISMATCH",
            "DATABASE_SYMLINK_NOT_ALLOWED",
            "INVALID_DATABASE_PATH",
            "DATABASE_PERMISSION_FAILED",
            "EXPORT_FAILED",
        }
        return EXIT_STORAGE if exc.code in storage_errors else EXIT_VALIDATION
    except ValidationError as exc:
        _emit({"error": "RECORD_VALIDATION_FAILED", "message": str(exc)}, True)
        return EXIT_VALIDATION
    except FileNotFoundError as exc:
        _emit({"error": "FILE_NOT_FOUND", "message": str(exc)}, True)
        return EXIT_INPUT
    except PermissionError as exc:
        _emit({"error": "PERMISSION_DENIED", "message": str(exc)}, True)
        return EXIT_STORAGE
    except Exception as exc:  # last-resort CLI boundary; details are shown locally only
        _emit({"error": "UNEXPECTED_ERROR", "message": str(exc)}, True)
        return EXIT_STORAGE


if __name__ == "__main__":
    raise SystemExit(main())