from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from pydantic import ValidationError

from truth_engine.models import (
    CapabilitySnapshot,
    ExecutionBudget,
    ExecutionContext,
    ExecutionMode,
    ModelCallLevel,
    ModelContext,
    Run,
    TaskContext,
    TaskType,
    default_execution_budget,
)
from truth_engine.storage import SQLiteStore
from truth_engine.validators import TEValidationError


def _create_run(db: Path, *, max_calls: int = 2, capability: ModelCallLevel = ModelCallLevel.MULTIPLE) -> tuple[SQLiteStore, Run]:
    store = SQLiteStore(db)
    store.initialize()
    budget = default_execution_budget(ExecutionMode.STANDARD, max_cost_usd=0.02)
    budget = budget.model_copy(update={"max_model_calls": max_calls})
    run = Run(
        task=TaskContext(task_type=TaskType.ANALYTICAL, user_language="en", output_language="en"),
        model=(ModelContext(provider="test-provider", requested_model="test-model") if capability != ModelCallLevel.NONE else ModelContext()),
        execution=ExecutionContext(
            mode=ExecutionMode.STANDARD,
            capability_snapshot=CapabilitySnapshot(model_calls=capability),
            budget=budget,
        ),
    )
    store.save_record("run", run)
    return store, run


def _reserve(store: SQLiteStore, run: Run, request_key: str):
    return store.reserve_budget_request(
        run_id=run.run_id,
        request_key=request_key,
        estimated_input_tokens=1000,
        reserved_output_tokens=500,
        estimated_cost_usd=0.004,
        pricing_source="test-price-snapshot:2026-12-07",
        estimated_duration_seconds=8,
        actor_id="test",
        reason="Test budget reservation",
    )


def test_atomic_reservations_prevent_double_spending(tmp_path: Path) -> None:
    store, run = _create_run(tmp_path / "atomic.sqlite3", max_calls=1, capability=ModelCallLevel.SINGLE)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda key: _reserve(SQLiteStore(store.path), run, key), ["request-race-0001", "request-race-0002"]))
    allowed = [item for item in results if item[0] is not None]
    denied = [item for item in results if item[0] is None]
    assert len(allowed) == 1
    assert len(denied) == 1
    assert "SINGLE_CALL_CAPABILITY_EXHAUSTED" in denied[0][1].reason_codes
    assert len(store.list_budget_reservations(run.run_id, active_only=True)) == 1
    valid, message = store.verify_audit_chain()
    assert valid, message


def test_active_reservation_counts_against_all_resource_budgets(tmp_path: Path) -> None:
    store, run = _create_run(tmp_path / "reservation-headroom.sqlite3", max_calls=2)
    reservation, decision = _reserve(store, run, "request-headroom-01")
    assert reservation is not None and decision.allowed

    usage = store.budget_usage_with_reservations(run.run_id)
    assert usage.model_calls_started == 1
    assert usage.input_tokens_used == 1000
    assert usage.output_tokens_used == 500
    assert usage.cost_usd_used == pytest.approx(0.004)
    assert usage.elapsed_seconds == pytest.approx(8)


def test_reservation_settlement_is_atomic_and_idempotently_blocked(tmp_path: Path) -> None:
    store, run = _create_run(tmp_path / "settle.sqlite3", max_calls=2)
    reservation, decision = _reserve(store, run, "request-settle-0001")
    assert reservation is not None and decision.allowed

    usage, violations = store.settle_budget_reservation(
        reservation_id=reservation.reservation_id,
        input_tokens=900,
        output_tokens=420,
        cost_usd=0.0032,
        elapsed_seconds=6.5,
        actor_id="test",
        reason="Provider-reported usage",
    )
    assert usage.model_calls_started == 1
    assert usage.input_tokens_used == 900
    assert usage.output_tokens_used == 420
    assert usage.cost_usd_used == pytest.approx(0.0032)
    assert not violations
    settled = store.list_budget_reservations(run.run_id)
    assert settled[0]["status"] == "CONSUMED"
    assert settled[0]["actual_usage"]["input_tokens"] == 900

    with pytest.raises(TEValidationError, match="Only RESERVED requests can be settled"):
        store.settle_budget_reservation(
            reservation_id=reservation.reservation_id,
            input_tokens=900,
            output_tokens=420,
            cost_usd=0.0032,
            elapsed_seconds=6.5,
            actor_id="test",
            reason="Duplicate settlement attempt",
        )
    valid, message = store.verify_audit_chain()
    assert valid, message


def test_actual_overrun_is_preserved_and_blocks_follow_up_reservations(tmp_path: Path) -> None:
    store, run = _create_run(tmp_path / "overrun.sqlite3", max_calls=2)
    reservation, decision = _reserve(store, run, "request-overrun-0001")
    assert reservation is not None and decision.allowed
    usage, violations = store.settle_budget_reservation(
        reservation_id=reservation.reservation_id,
        input_tokens=2000,
        output_tokens=1000,
        cost_usd=0.03,
        elapsed_seconds=12,
        actor_id="test",
        reason="Provider returned higher usage than reserved",
    )
    assert usage.cost_usd_used == pytest.approx(0.03)
    assert "COST_BUDGET_EXCEEDED" in violations
    next_reservation, next_decision = _reserve(store, run, "request-overrun-0002")
    assert next_reservation is None
    assert "COST_BUDGET_EXCEEDED" in next_decision.reason_codes


def test_release_requires_non_execution_confirmation(tmp_path: Path) -> None:
    store, run = _create_run(tmp_path / "release.sqlite3", max_calls=2)
    reservation, decision = _reserve(store, run, "request-release-01")
    assert reservation is not None and decision.allowed
    with pytest.raises(TEValidationError, match="explicit confirmation"):
        store.release_budget_reservation(
            reservation_id=reservation.reservation_id,
            actor_id="test",
            reason="Not sure whether request started",
            not_started_confirmed=False,
        )
    released = store.release_budget_reservation(
        reservation_id=reservation.reservation_id,
        actor_id="test",
        reason="Confirmed the provider request was never submitted",
        not_started_confirmed=True,
    )
    assert released.status.value == "RELEASED"
    valid, message = store.verify_audit_chain()
    assert valid, message


def test_reserved_record_tampering_is_detected(tmp_path: Path) -> None:
    store, run = _create_run(tmp_path / "tamper-reservation.sqlite3", max_calls=2)
    reservation, decision = _reserve(store, run, "request-tamper-01")
    assert reservation is not None and decision.allowed
    with store._connect() as db:
        db.execute(
            "UPDATE budget_reservations SET body_json=replace(body_json, '0.004', '0.014') WHERE reservation_id=?",
            (reservation.reservation_id,),
        )
    valid, message = store.verify_audit_chain()
    assert not valid
    assert "record hash mismatch: budget-reservation" in message


def test_model_call_without_declared_provider_capability_is_denied(tmp_path: Path) -> None:
    store, run = _create_run(tmp_path / "no-capability.sqlite3", max_calls=2, capability=ModelCallLevel.NONE)
    reservation, decision = _reserve(store, run, "request-no-capability")
    assert reservation is None
    assert "MODEL_CALL_CAPABILITY_UNAVAILABLE" in decision.reason_codes


def test_duplicate_request_key_is_denied_and_audited(tmp_path: Path) -> None:
    store, run = _create_run(tmp_path / "duplicate-key.sqlite3", max_calls=2)
    first, decision = _reserve(store, run, "request-idem-0001")
    assert first is not None and decision.allowed

    duplicate, denied = _reserve(store, run, "request-idem-0001")
    assert duplicate is None
    assert not denied.allowed
    assert denied.reason_codes == ["BUDGET_REQUEST_KEY_REUSED"]
    assert len(store.list_budget_reservations(run.run_id, active_only=True)) == 1
    valid, message = store.verify_audit_chain()
    assert valid, message
    events = [event for event in store.audit_events() if event["run_id"] == run.run_id]
    assert any(
        event["event_type"] == "BUDGET_PREFLIGHT_CHECKED"
        and "BUDGET_REQUEST_KEY_REUSED" in event["payload_json"]
        for event in events
    )


def test_request_key_rejects_whitespace_and_control_characters(tmp_path: Path) -> None:
    store, run = _create_run(tmp_path / "invalid-key.sqlite3")
    with pytest.raises(TEValidationError, match="safe ASCII"):
        store.reserve_budget_request(
            run_id=run.run_id,
            request_key="bad key\n123",
            estimated_input_tokens=100,
            reserved_output_tokens=100,
            estimated_cost_usd=0.001,
            pricing_source="test-price-snapshot:2026-12-07",
            estimated_duration_seconds=2,
            actor_id="test",
            reason="Reject an invalid idempotency key",
        )