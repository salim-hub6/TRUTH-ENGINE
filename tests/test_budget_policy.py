from __future__ import annotations

import pytest
from pydantic import ValidationError

from truth_engine.models import (
    BudgetUsage,
    ExecutionBudget,
    ExecutionMode,
    authorize_model_call,
    default_execution_budget,
    estimate_cost_usd,
    evaluate_budget_usage,
    record_model_call_usage, ModelCallLevel,
)


def test_mode_profiles_bound_calls_tokens_and_parallelism() -> None:
    fast = default_execution_budget(ExecutionMode.FAST)
    standard = default_execution_budget(ExecutionMode.STANDARD)
    deep = default_execution_budget(ExecutionMode.DEEP)
    assert (fast.max_model_calls, fast.max_review_rounds, fast.max_parallel_reviewers) == (1, 0, 0)
    assert (standard.max_model_calls, standard.max_review_rounds, standard.max_parallel_reviewers) == (2, 1, 0)
    assert (deep.max_model_calls, deep.max_review_rounds, deep.max_parallel_reviewers) == (5, 4, 0)
    assert fast.max_cost_usd is None


def test_mode_rejects_budget_that_exceeds_model_call_ceiling() -> None:
    with pytest.raises(ValidationError, match="FAST mode permits at most 1 model call"):
        from truth_engine.models import ExecutionContext
        ExecutionContext(mode=ExecutionMode.FAST, budget=ExecutionBudget(max_model_calls=2, max_review_rounds=0, max_call_seconds=15, max_wall_seconds=20, max_cost_usd=0))


def test_paid_call_requires_explicit_cost_ceiling_and_price_quote() -> None:
    budget = default_execution_budget(ExecutionMode.STANDARD)
    decision = authorize_model_call(
        budget, BudgetUsage(), estimated_input_tokens=500, reserved_output_tokens=500,
        estimated_cost_usd=0.001, pricing_source="provider-price-snapshot:2026-12-07", estimated_duration_seconds=5,
        model_call_capability=ModelCallLevel.SINGLE,
    )
    assert not decision.allowed
    assert "COST_CEILING_NOT_CONFIGURED" in decision.reason_codes

    capped = default_execution_budget(ExecutionMode.STANDARD, max_cost_usd=0.01)
    missing_quote = authorize_model_call(
        capped, BudgetUsage(), estimated_input_tokens=500, reserved_output_tokens=500,
        estimated_cost_usd=None, pricing_source=None, estimated_duration_seconds=5,
        model_call_capability=ModelCallLevel.SINGLE,
    )
    assert not missing_quote.allowed
    assert "VALID_PRICE_QUOTE_REQUIRED" in missing_quote.reason_codes


def test_zero_cost_provider_must_still_have_explicit_zero_cost_cap() -> None:
    budget = default_execution_budget(ExecutionMode.FAST, max_cost_usd=0)
    decision = authorize_model_call(
        budget, BudgetUsage(), estimated_input_tokens=100, reserved_output_tokens=100,
        estimated_cost_usd=0, pricing_source="provider-declared-free-tier:2026-12-07", estimated_duration_seconds=3,
        model_call_capability=ModelCallLevel.SINGLE,
    )
    assert decision.allowed


def test_cost_token_and_latency_caps_block_call_before_execution() -> None:
    budget = default_execution_budget(ExecutionMode.STANDARD, max_cost_usd=0.005)
    usage = BudgetUsage(input_tokens_used=7500, output_tokens_used=1500, cost_usd_used=0.004, elapsed_seconds=20)
    decision = authorize_model_call(
        budget, usage, estimated_input_tokens=1000, reserved_output_tokens=600,
        estimated_cost_usd=0.002, pricing_source="provider-price-snapshot:2026-12-07", estimated_duration_seconds=30,
        model_call_capability=ModelCallLevel.SINGLE,
    )
    assert not decision.allowed
    assert {"INPUT_TOKEN_BUDGET_EXCEEDED", "OUTPUT_TOKEN_BUDGET_EXCEEDED", "TOTAL_TOKEN_BUDGET_EXCEEDED", "COST_BUDGET_EXCEEDED", "WALL_TIME_BUDGET_EXCEEDED"}.issubset(set(decision.reason_codes))


def test_call_count_and_review_round_limits_block_extra_requests() -> None:
    budget = default_execution_budget(ExecutionMode.STANDARD, max_cost_usd=0.1)
    usage = BudgetUsage(model_calls_started=2, review_rounds_started=1)
    decision = authorize_model_call(
        budget, usage, estimated_input_tokens=100, reserved_output_tokens=100,
        estimated_cost_usd=0.001, pricing_source="provider-price-snapshot:2026-12-07", estimated_duration_seconds=1, review_round=True,
        model_call_capability=ModelCallLevel.MULTIPLE,
    )
    assert not decision.allowed
    assert "MODEL_CALL_BUDGET_EXHAUSTED" in decision.reason_codes
    assert "REVIEW_ROUND_BUDGET_EXHAUSTED" in decision.reason_codes


def test_parallel_review_requires_separate_contexts_and_distinct_instances() -> None:
    budget = default_execution_budget(ExecutionMode.DEEP, max_cost_usd=1.0).model_copy(update={"max_parallel_reviewers": 2})
    decision = authorize_model_call(
        budget, BudgetUsage(), estimated_input_tokens=100, reserved_output_tokens=100,
        estimated_cost_usd=0.001, pricing_source="provider-price-snapshot:2026-12-07", estimated_duration_seconds=2, active_parallel_reviewers=1,
        model_call_capability=ModelCallLevel.MULTIPLE,
    )
    assert not decision.allowed
    assert "SEPARATE_REVIEW_CONTEXTS_REQUIRED" in decision.reason_codes
    assert "INDEPENDENT_REVIEWER_INSTANCE_REQUIRED" in decision.reason_codes

    permitted = authorize_model_call(
        budget, BudgetUsage(), estimated_input_tokens=100, reserved_output_tokens=100,
        estimated_cost_usd=0.001, pricing_source="provider-price-snapshot:2026-12-07", estimated_duration_seconds=2, active_parallel_reviewers=1,
        separate_contexts_available=True, distinct_reviewer_instances_available=True,
        model_call_capability=ModelCallLevel.MULTIPLE,
    )
    assert permitted.allowed


def test_retries_consume_model_call_budget_and_have_separate_cap() -> None:
    budget = default_execution_budget(ExecutionMode.DEEP, max_cost_usd=1.0)
    usage = BudgetUsage(model_calls_started=5, retries_used=1)
    decision = authorize_model_call(
        budget, usage, estimated_input_tokens=100, reserved_output_tokens=100,
        estimated_cost_usd=0.001, pricing_source="provider-price-snapshot:2026-12-07", estimated_duration_seconds=2, retry=True,
        model_call_capability=ModelCallLevel.MULTIPLE,
    )
    assert not decision.allowed
    assert "MODEL_CALL_BUDGET_EXHAUSTED" in decision.reason_codes
    assert "RETRY_BUDGET_EXHAUSTED" in decision.reason_codes


def test_observed_overrun_is_recorded_and_reported_not_discarded() -> None:
    budget = default_execution_budget(ExecutionMode.FAST, max_cost_usd=0.01)
    usage = record_model_call_usage(
        BudgetUsage(), input_tokens=5000, output_tokens=1200, cost_usd=0.02,
        elapsed_seconds=25,
    )
    issues = evaluate_budget_usage(budget, usage)
    assert set(issues) == {
        "INPUT_TOKEN_BUDGET_EXCEEDED", "OUTPUT_TOKEN_BUDGET_EXCEEDED",
        "TOTAL_TOKEN_BUDGET_EXCEEDED", "COST_BUDGET_EXCEEDED",
        "WALL_TIME_BUDGET_EXCEEDED",
    }
    assert usage.cost_usd_used == 0.02


def test_price_estimate_uses_adapter_supplied_rates() -> None:
    estimate = estimate_cost_usd(
        input_tokens=1_000_000, output_tokens=500_000,
        input_rate_per_million_usd=0.20, output_rate_per_million_usd=0.80,
    )
    assert estimate == pytest.approx(0.60)


def test_price_estimate_rejects_non_finite_rates() -> None:
    with pytest.raises(ValueError, match="finite"):
        estimate_cost_usd(
            input_tokens=10, output_tokens=10,
            input_rate_per_million_usd=float("nan"), output_rate_per_million_usd=0.2,
        )


def test_model_call_requires_declared_capability() -> None:
    budget = default_execution_budget(ExecutionMode.FAST, max_cost_usd=0.01)
    decision = authorize_model_call(
        budget, BudgetUsage(), estimated_input_tokens=100, reserved_output_tokens=100,
        estimated_cost_usd=0.001, pricing_source="provider-price-snapshot:2026-12-07",
        estimated_duration_seconds=2,
    )
    assert not decision.allowed
    assert "MODEL_CALL_CAPABILITY_UNAVAILABLE" in decision.reason_codes