"""Offline budget preflight and usage-accounting commands."""
from __future__ import annotations

import argparse
import json
from typing import Any

from .models import (
    Run, authorize_model_call, evaluate_budget_usage,
)
from .storage import SQLiteStore
from .validators import TEValidationError

EXIT_OK = 0
EXIT_INPUT = 2
EXIT_VALIDATION = 3


def _emit(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, default=str))


def _load_run(store: SQLiteStore, run_id: str) -> Run:
    payload = store.get_record("run", run_id)
    if payload is None:
        raise TEValidationError("RUN_NOT_FOUND", f"Run not found: {run_id}")
    return Run.model_validate(payload)


def cmd_budget_check(args: argparse.Namespace) -> int:
    store = SQLiteStore(args.db)
    run = _load_run(store, args.run_id)
    effective_usage = store.budget_usage_with_reservations(args.run_id)
    decision = authorize_model_call(
        run.execution.budget,
        effective_usage,
        estimated_input_tokens=args.estimated_input_tokens,
        reserved_output_tokens=args.reserved_output_tokens,
        estimated_cost_usd=args.estimated_cost_usd,
        pricing_source=args.pricing_source,
        estimated_duration_seconds=args.estimated_duration_seconds,
        review_round=args.review_round,
        retry=args.retry,
        active_parallel_reviewers=args.active_parallel_reviewers,
        separate_contexts_available=run.execution.capability_snapshot.separate_contexts.value == "AVAILABLE",
        distinct_reviewer_instances_available=(
            run.execution.capability_snapshot.distinct_agent_instances.value == "AVAILABLE"
            or run.execution.capability_snapshot.distinct_model_instances.value == "AVAILABLE"
        ),
        model_call_capability=run.execution.capability_snapshot.model_calls,
    )
    payload = decision.model_dump(mode="json")
    store.record_budget_preflight(
        args.run_id, payload, actor_id=args.actor, reason=args.reason,
    )
    _emit({"run_id": args.run_id, **payload, "audit_recorded": True, "advisory_only": True, "may_send_request": False})
    return EXIT_OK if decision.allowed else EXIT_VALIDATION


def cmd_budget_report(args: argparse.Namespace) -> int:
    run = _load_run(SQLiteStore(args.db), args.run_id)
    budget = run.execution.budget
    usage = run.execution.usage
    reservations = SQLiteStore(args.db).list_budget_reservations(args.run_id, active_only=True)
    effective_usage = SQLiteStore(args.db).budget_usage_with_reservations(args.run_id)
    violations = evaluate_budget_usage(budget, effective_usage)
    report = {
        "run_id": args.run_id,
        "mode": run.execution.mode.value,
        "budget": budget.model_dump(mode="json"),
        "usage": usage.model_dump(mode="json"),
        "effective_usage_including_reservations": effective_usage.model_dump(mode="json"),
        "cost_ceiling_configured": budget.max_cost_usd is not None,
        "model_call_capability": run.execution.capability_snapshot.model_calls.value,
        "provider_adapter_available": False,
        "provider_execution_supported_by_mvp": False,
        "remaining": {
            "model_calls": max(0, budget.max_model_calls - effective_usage.model_calls_started),
            "input_tokens": None if budget.max_input_tokens is None else max(0, budget.max_input_tokens - effective_usage.input_tokens_used),
            "output_tokens": None if budget.max_output_tokens is None else max(0, budget.max_output_tokens - effective_usage.output_tokens_used),
            "total_tokens": None if budget.max_total_tokens is None else max(0, budget.max_total_tokens - effective_usage.total_tokens_used),
            "cost_usd": None if budget.max_cost_usd is None else round(max(0.0, budget.max_cost_usd - effective_usage.cost_usd_used), 8),
            "wall_seconds": max(0.0, budget.max_wall_seconds - effective_usage.elapsed_seconds),
            "review_rounds": max(0, budget.max_review_rounds - effective_usage.review_rounds_started),
        },
        "active_reservations": reservations,
        "reserved_headroom": {
            "count": len(reservations),
            "input_tokens": sum(item["estimated_input_tokens"] for item in reservations),
            "output_tokens": sum(item["reserved_output_tokens"] for item in reservations),
            "cost_usd": round(sum(item["estimated_cost_usd"] for item in reservations), 8),
            "duration_seconds": round(sum(item["estimated_duration_seconds"] for item in reservations), 3),
        },
        "violations": violations,
        "status": "WITHIN_BUDGET" if not violations else "OVER_BUDGET",
    }
    _emit(report)
    return EXIT_OK if not violations else EXIT_VALIDATION


def cmd_budget_reserve(args: argparse.Namespace) -> int:
    store = SQLiteStore(args.db)
    reservation, decision = store.reserve_budget_request(
        run_id=args.run_id, request_key=args.request_key,
        estimated_input_tokens=args.estimated_input_tokens,
        reserved_output_tokens=args.reserved_output_tokens,
        estimated_cost_usd=args.estimated_cost_usd, pricing_source=args.pricing_source,
        estimated_duration_seconds=args.estimated_duration_seconds,
        review_round=args.review_round, retry=args.retry,
        active_parallel_reviewers=args.active_parallel_reviewers,
        actor_id=args.actor, reason=args.reason,
    )
    _emit({
        "run_id": args.run_id, "allowed": decision.allowed,
        "decision": decision.model_dump(mode="json"),
        "reservation": None if reservation is None else reservation.model_dump(mode="json"),
        "reservation_created": reservation is not None,
    })
    return EXIT_OK if reservation is not None else EXIT_VALIDATION


def cmd_budget_record(args: argparse.Namespace) -> int:
    store = SQLiteStore(args.db)
    usage, violations = store.settle_budget_reservation(
        reservation_id=args.reservation_id,
        input_tokens=args.input_tokens, output_tokens=args.output_tokens,
        cost_usd=args.cost_usd, elapsed_seconds=args.elapsed_seconds,
        actor_id=args.actor, reason=args.reason,
    )
    _emit({
        "reservation_id": args.reservation_id,
        "usage_recorded": True,
        "usage": usage.model_dump(mode="json"),
        "violations": violations,
        "status": "WITHIN_BUDGET" if not violations else "OVER_BUDGET_RECORDED",
    })
    return EXIT_OK if not violations else EXIT_VALIDATION


def cmd_budget_release(args: argparse.Namespace) -> int:
    reservation = SQLiteStore(args.db).release_budget_reservation(
        reservation_id=args.reservation_id, actor_id=args.actor,
        reason=args.reason, not_started_confirmed=args.not_started_confirmed,
    )
    _emit({"released": True, "reservation": reservation.model_dump(mode="json")})
    return EXIT_OK


def register_budget_commands(sub: argparse._SubParsersAction) -> None:
    budget = sub.add_parser("budget", help="Preflight and audit execution budgets")
    budget_sub = budget.add_subparsers(dest="budget_command", required=True)

    check = budget_sub.add_parser("check", help="Preflight one planned model request without executing it")
    check.add_argument("--run-id", required=True)
    check.add_argument("--estimated-input-tokens", type=int, required=True)
    check.add_argument("--reserved-output-tokens", type=int, required=True)
    check.add_argument("--estimated-cost-usd", type=float)
    check.add_argument("--pricing-source", help="Reference to the provider/model price snapshot used for this quote")
    check.add_argument("--estimated-duration-seconds", type=float, default=10.0)
    check.add_argument("--review-round", action="store_true")
    check.add_argument("--retry", action="store_true")
    check.add_argument("--active-parallel-reviewers", type=int, default=0)
    check.add_argument("--actor", default="local-user")
    check.add_argument("--reason", default="Offline budget preflight")
    check.add_argument("--db", default=".truth-engine/truth-engine.sqlite3")
    check.set_defaults(func=cmd_budget_check)

    reserve = budget_sub.add_parser("reserve", help="Atomically reserve call, token, time, and cost budget before provider execution")
    reserve.add_argument("--run-id", required=True)
    reserve.add_argument("--request-key", required=True, help="Unique idempotency key for this one planned provider request")
    reserve.add_argument("--estimated-input-tokens", type=int, required=True)
    reserve.add_argument("--reserved-output-tokens", type=int, required=True)
    reserve.add_argument("--estimated-cost-usd", type=float, required=True)
    reserve.add_argument("--pricing-source", required=True)
    reserve.add_argument("--estimated-duration-seconds", type=float, required=True)
    reserve.add_argument("--review-round", action="store_true")
    reserve.add_argument("--retry", action="store_true")
    reserve.add_argument("--active-parallel-reviewers", type=int, default=0)
    reserve.add_argument("--actor", default="local-user")
    reserve.add_argument("--reason", required=True)
    reserve.add_argument("--db", default=".truth-engine/truth-engine.sqlite3")
    reserve.set_defaults(func=cmd_budget_reserve)

    report = budget_sub.add_parser("report", help="Report budget usage, reservations, headroom, and overruns")
    report.add_argument("--run-id", required=True)
    report.add_argument("--db", default=".truth-engine/truth-engine.sqlite3")
    report.set_defaults(func=cmd_budget_report)

    record = budget_sub.add_parser("record", help="Record observed model usage; does not call a model")
    record.add_argument("--reservation-id", required=True)
    record.add_argument("--input-tokens", type=int, required=True)
    record.add_argument("--output-tokens", type=int, required=True)
    record.add_argument("--cost-usd", type=float, required=True)
    record.add_argument("--elapsed-seconds", type=float, required=True)
    record.add_argument("--reason", required=True)
    record.add_argument("--actor", default="local-user")
    record.add_argument("--db", default=".truth-engine/truth-engine.sqlite3")
    record.set_defaults(func=cmd_budget_record)

    release = budget_sub.add_parser("release", help="Release only after confirming that the provider request never started")
    release.add_argument("--reservation-id", required=True)
    release.add_argument("--not-started-confirmed", action="store_true", required=True)
    release.add_argument("--reason", required=True)
    release.add_argument("--actor", default="local-user")
    release.add_argument("--db", default=".truth-engine/truth-engine.sqlite3")
    release.set_defaults(func=cmd_budget_release)