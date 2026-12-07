"""Argument parser assembly for the TRUTH ENGINE CLI."""
from __future__ import annotations

import argparse

from . import __version__
from .models import (
    CapabilityState, EvidenceStatus, ExecutionMode, ModelCallLevel,
    RECORD_MODELS, RiskLevel, RunStatus, SCHEMA_MODELS, TaskType,
)
from .cli import (
    DEFAULT_DB, cmd_audit_list, cmd_audit_verify, cmd_claim_adjudicate,
    cmd_evaluate_summarize, cmd_export, cmd_import, cmd_init, cmd_link_review,
    cmd_list, cmd_matrix_validate, cmd_run_create, cmd_run_transition,
    cmd_schemas_export, cmd_show, cmd_validate,
)
from .cli_budget import register_budget_commands


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="truth-engine", description="TRUTH ENGINE v5.0 offline MVP")
    parser.add_argument("--version", action="version", version=f"TRUTH ENGINE v5.0 MVP {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Initialize a local SQLite database")
    init.add_argument("--db", default=str(DEFAULT_DB))
    init.set_defaults(func=cmd_init)

    validate = sub.add_parser("validate", help="Validate JSONL records without importing them")
    validate.add_argument("--kind", choices=sorted(RECORD_MODELS), required=True)
    validate.add_argument("--input", required=True)
    validate.set_defaults(func=cmd_validate)

    imp = sub.add_parser("import-jsonl", help="Import validated JSONL records into SQLite")
    imp.add_argument("--kind", choices=sorted(RECORD_MODELS), required=True)
    imp.add_argument("--input", required=True)
    imp.add_argument("--db", default=str(DEFAULT_DB))
    imp.add_argument("--actor", default="local-user")
    imp.set_defaults(func=cmd_import)

    listing = sub.add_parser("list", help="List stored records")
    listing.add_argument("--kind", choices=sorted(RECORD_MODELS), required=True)
    listing.add_argument("--db", default=str(DEFAULT_DB))
    listing.add_argument("--limit", type=int, default=100)
    listing.add_argument("--json", action="store_true")
    listing.set_defaults(func=cmd_list)

    show = sub.add_parser("show", help="Show a stored record")
    show.add_argument("--kind", choices=sorted(RECORD_MODELS), required=True)
    show.add_argument("--id", required=True)
    show.add_argument("--language")
    show.add_argument("--db", default=str(DEFAULT_DB))
    show.set_defaults(func=cmd_show)

    export = sub.add_parser("export-jsonl", help="Export stored records to JSONL")
    export.add_argument("--kind", choices=sorted(RECORD_MODELS), required=True)
    export.add_argument("--output", required=True)
    export.add_argument("--db", default=str(DEFAULT_DB))
    export.add_argument("--include-private", action="store_true", help="Allow export of PRIVATE_HELD_OUT evaluation cases")
    export.add_argument("--include-sensitive", action="store_true", help="Allow export of non-public evidence records")
    export.set_defaults(func=cmd_export)

    run = sub.add_parser("run", help="Run-record operations")
    run_sub = run.add_subparsers(dest="run_command", required=True)
    run_create = run_sub.add_parser("create", help="Create a new offline run")
    run_create.add_argument("--task-type", choices=[x.value for x in TaskType], default=TaskType.OTHER.value)
    run_create.add_argument("--language", default="en")
    run_create.add_argument("--output-language")
    run_create.add_argument("--risk", choices=[x.value for x in RiskLevel], default=RiskLevel.UNASSESSED.value)
    run_create.add_argument("--project", default="truth-engine")
    run_create.add_argument("--protocol-version", default="5.0.0-draft")
    run_create.add_argument("--current-information-required", action="store_true")
    run_create.add_argument("--high-impact-domain", action="store_true")
    run_create.add_argument("--source-conflict-detected", action="store_true")
    run_create.add_argument("--evidence-insufficient", action="store_true")
    run_create.add_argument("--mode", choices=["AUTO", *[x.value for x in ExecutionMode]], default="AUTO")
    run_create.add_argument("--model-calls", choices=[x.value for x in ModelCallLevel], default=ModelCallLevel.NONE.value)
    run_create.add_argument("--provider", help="Planned provider identity; metadata only, no call is made")
    run_create.add_argument("--requested-model", help="Planned model identifier; metadata only, no call is made")
    run_create.add_argument("--separate-contexts", choices=[x.value for x in CapabilityState], default=CapabilityState.UNKNOWN.value)
    run_create.add_argument("--distinct-model-instances", choices=[x.value for x in CapabilityState], default=CapabilityState.UNKNOWN.value)
    run_create.add_argument("--distinct-agent-instances", choices=[x.value for x in CapabilityState], default=CapabilityState.UNKNOWN.value)
    run_create.add_argument("--max-review-rounds", type=int)
    run_create.add_argument("--max-model-calls", type=int)
    run_create.add_argument("--max-tool-calls", type=int)
    run_create.add_argument("--max-wall-seconds", type=int)
    run_create.add_argument("--max-call-seconds", type=int)
    run_create.add_argument("--max-input-tokens", type=int)
    run_create.add_argument("--max-output-tokens", type=int)
    run_create.add_argument("--max-total-tokens", type=int)
    run_create.add_argument("--max-cost-usd", type=float)
    run_create.add_argument("--max-retries", type=int)
    run_create.add_argument("--max-parallel-reviewers", type=int)
    run_create.add_argument("--db", default=str(DEFAULT_DB))
    run_create.add_argument("--actor", default="local-user")
    run_create.set_defaults(func=cmd_run_create)
    transition = run_sub.add_parser("transition", help="Change run lifecycle state with an audit event")
    transition.add_argument("--run-id", required=True)
    transition.add_argument("--status", choices=[x.value for x in RunStatus], required=True)
    transition.add_argument("--reason", required=True)
    transition.add_argument("--actor", default="local-user")
    transition.add_argument("--db", default=str(DEFAULT_DB))
    transition.set_defaults(func=cmd_run_transition)

    link = sub.add_parser("link", help="Evidence-link review operations")
    link_sub = link.add_subparsers(dest="link_command", required=True)
    link_review = link_sub.add_parser("review", help="Record a local user attestation for an imported evidence link")
    link_review.add_argument("--link-id", required=True)
    link_review.add_argument("--reviewer-id", required=True)
    link_review.add_argument("--rationale", required=True)
    link_review.add_argument("--actor", default="local-user")
    link_review.add_argument("--db", default=str(DEFAULT_DB))
    link_review.set_defaults(func=cmd_link_review)

    claim = sub.add_parser("claim", help="Claim adjudication operations")
    claim_sub = claim.add_subparsers(dest="claim_command", required=True)
    adjudicate = claim_sub.add_parser("adjudicate", help="Set claim evidence status with rationale")
    adjudicate.add_argument("--claim-id", required=True)
    adjudicate.add_argument("--status", choices=[x.value for x in EvidenceStatus if x != EvidenceStatus.NOT_ASSESSED], required=True)
    adjudicate.add_argument("--rationale", required=True)
    adjudicate.add_argument("--actor", default="local-reviewer")
    adjudicate.add_argument("--db", default=str(DEFAULT_DB))
    adjudicate.set_defaults(func=cmd_claim_adjudicate)

    audit = sub.add_parser("audit", help="Audit-log operations")
    audit_sub = audit.add_subparsers(dest="audit_command", required=True)
    audit_verify = audit_sub.add_parser("verify", help="Verify the append-only hash chain")
    audit_verify.add_argument("--db", default=str(DEFAULT_DB))
    audit_verify.set_defaults(func=cmd_audit_verify)
    audit_list = audit_sub.add_parser("list", help="List audit events")
    audit_list.add_argument("--db", default=str(DEFAULT_DB))
    audit_list.set_defaults(func=cmd_audit_list)

    register_budget_commands(sub)

    matrix = sub.add_parser("matrix", help="Evaluation matrix operations")
    matrix_sub = matrix.add_subparsers(dest="matrix_command", required=True)
    matrix_validate = matrix_sub.add_parser("validate", help="Validate matrix keys and uniqueness")
    matrix_validate.add_argument("--input", required=True)
    matrix_validate.add_argument("--expected-condition", action="append")
    matrix_validate.add_argument("--expected-case-id", action="append")
    matrix_validate.add_argument("--expected-cases-file", help="JSONL case inventory used to derive expected IDs and languages")
    matrix_validate.add_argument("--expected-language", action="append")
    matrix_validate.add_argument("--expected-trial", type=int, action="append")
    matrix_validate.set_defaults(func=cmd_matrix_validate)

    evaluate = sub.add_parser("evaluate", help="Offline evaluation operations")
    eval_sub = evaluate.add_subparsers(dest="evaluate_command", required=True)
    summarize = eval_sub.add_parser("summarize", help="Summarize manually adjudicated CSV results")
    summarize.add_argument("--input", required=True)
    summarize.add_argument("--output", required=True)
    summarize.set_defaults(func=cmd_evaluate_summarize)

    schemas = sub.add_parser("schemas", help="Export JSON Schemas generated from Pydantic contracts")
    schemas_sub = schemas.add_subparsers(dest="schemas_command", required=True)
    schema_export = schemas_sub.add_parser("export")
    schema_export.add_argument("--output-dir", required=True)
    schema_export.set_defaults(func=cmd_schemas_export)
    return parser
