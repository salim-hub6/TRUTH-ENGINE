from __future__ import annotations

from math import isfinite
from typing import Literal

from pydantic import Field

from .base import StrictRecord
from .enums import (
    EvidenceDirection, EvidenceStatus, ExecutionMode, ModelCallLevel, RiskLevel, TaskType,
)
from .workflow import TaskContext, Run, ExecutionBudget, BudgetUsage, BudgetReservation
from .evidence import Claim, ClaimEvidenceLink, Evidence, Check, AuditEvent
from .evaluation import EvaluationCase, EvaluationMatrix, EvaluationResult
from .enums import AuditEventType



class BudgetGateDecision(StrictRecord):
    allowed: bool
    reason_codes: list[str] = Field(default_factory=list)
    estimated_cost_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    pricing_source: str | None = Field(default=None, max_length=512)
    estimated_total_tokens: int = Field(default=0, ge=0)
    estimated_duration_seconds: float = Field(default=0, ge=0, allow_inf_nan=False)


def default_execution_budget(mode: ExecutionMode, *, max_cost_usd: float | None = None) -> ExecutionBudget:
    """Return a bounded mode profile; cost remains disabled unless explicitly capped."""
    profiles = {
        ExecutionMode.FAST: dict(
            max_model_calls=1, max_review_rounds=0, max_tool_calls=0,
            max_wall_seconds=20, max_call_seconds=15,
            max_input_tokens=4000, max_output_tokens=1000, max_total_tokens=5000,
            max_retries=0, max_parallel_reviewers=0,
        ),
        ExecutionMode.STANDARD: dict(
            max_model_calls=2, max_review_rounds=1, max_tool_calls=0,
            max_wall_seconds=45, max_call_seconds=30,
            max_input_tokens=8000, max_output_tokens=2000, max_total_tokens=10000,
            max_retries=0, max_parallel_reviewers=0,
        ),
        ExecutionMode.DEEP: dict(
            max_model_calls=5, max_review_rounds=4, max_tool_calls=0,
            max_wall_seconds=180, max_call_seconds=60,
            max_input_tokens=24000, max_output_tokens=6000, max_total_tokens=30000,
            max_retries=1, max_parallel_reviewers=0,
        ),
    }
    return ExecutionBudget(**profiles[mode], max_cost_usd=max_cost_usd)


def authorize_model_call(
    budget: ExecutionBudget,
    usage: BudgetUsage,
    *,
    estimated_input_tokens: int,
    reserved_output_tokens: int,
    estimated_cost_usd: float | None,
    pricing_source: str | None = None,
    estimated_duration_seconds: float,
    review_round: bool = False,
    retry: bool = False,
    active_parallel_reviewers: int = 0,
    separate_contexts_available: bool = False,
    distinct_reviewer_instances_available: bool = False,
    model_call_capability: ModelCallLevel = ModelCallLevel.NONE,
) -> BudgetGateDecision:
    """Preflight one provider request. All retries consume the model-call budget."""
    reasons: list[str] = []
    projected_tokens = usage.total_tokens_used + estimated_input_tokens + reserved_output_tokens
    projected_input = usage.input_tokens_used + estimated_input_tokens
    projected_output = usage.output_tokens_used + reserved_output_tokens
    projected_cost = None if estimated_cost_usd is None else usage.cost_usd_used + estimated_cost_usd
    projected_duration = usage.elapsed_seconds + estimated_duration_seconds

    if estimated_input_tokens < 0 or reserved_output_tokens < 1:
        reasons.append("INVALID_TOKEN_RESERVATION")
    if estimated_duration_seconds <= 0 or not isfinite(estimated_duration_seconds):
        reasons.append("INVALID_DURATION_ESTIMATE")
    if model_call_capability == ModelCallLevel.NONE:
        reasons.append("MODEL_CALL_CAPABILITY_UNAVAILABLE")
    if model_call_capability == ModelCallLevel.SINGLE and usage.model_calls_started >= 1:
        reasons.append("SINGLE_CALL_CAPABILITY_EXHAUSTED")
    if usage.model_calls_started >= budget.max_model_calls:
        reasons.append("MODEL_CALL_BUDGET_EXHAUSTED")
    if review_round and usage.review_rounds_started >= budget.max_review_rounds:
        reasons.append("REVIEW_ROUND_BUDGET_EXHAUSTED")
    if retry and usage.retries_used >= budget.max_retries:
        reasons.append("RETRY_BUDGET_EXHAUSTED")
    if estimated_duration_seconds > budget.max_call_seconds:
        reasons.append("PER_CALL_TIMEOUT_EXCEEDED")
    if projected_duration > budget.max_wall_seconds:
        reasons.append("WALL_TIME_BUDGET_EXCEEDED")
    if budget.max_input_tokens is not None and projected_input > budget.max_input_tokens:
        reasons.append("INPUT_TOKEN_BUDGET_EXCEEDED")
    if budget.max_output_tokens is not None and projected_output > budget.max_output_tokens:
        reasons.append("OUTPUT_TOKEN_BUDGET_EXCEEDED")
    if budget.max_total_tokens is not None and projected_tokens > budget.max_total_tokens:
        reasons.append("TOTAL_TOKEN_BUDGET_EXCEEDED")
    if budget.max_cost_usd is None:
        reasons.append("COST_CEILING_NOT_CONFIGURED")
    elif (
        estimated_cost_usd is None
        or not isfinite(estimated_cost_usd)
        or estimated_cost_usd < 0
        or pricing_source is None
        or not pricing_source.strip()
    ):
        reasons.append("VALID_PRICE_QUOTE_REQUIRED")
    elif projected_cost is not None and projected_cost > budget.max_cost_usd:
        reasons.append("COST_BUDGET_EXCEEDED")
    if active_parallel_reviewers > budget.max_parallel_reviewers:
        reasons.append("PARALLEL_REVIEWER_BUDGET_EXCEEDED")
    if active_parallel_reviewers > 0 and not separate_contexts_available:
        reasons.append("SEPARATE_REVIEW_CONTEXTS_REQUIRED")
    if active_parallel_reviewers > 0 and not distinct_reviewer_instances_available:
        reasons.append("INDEPENDENT_REVIEWER_INSTANCE_REQUIRED")

    safe_cost = (
        estimated_cost_usd
        if estimated_cost_usd is not None and isfinite(estimated_cost_usd) and estimated_cost_usd >= 0
        else None
    )
    safe_duration = estimated_duration_seconds if isfinite(estimated_duration_seconds) and estimated_duration_seconds >= 0 else 0
    return BudgetGateDecision(
        allowed=not reasons,
        reason_codes=reasons,
        estimated_cost_usd=safe_cost,
        pricing_source=pricing_source.strip() if pricing_source and pricing_source.strip() else None,
        estimated_total_tokens=max(0, estimated_input_tokens + reserved_output_tokens),
        estimated_duration_seconds=safe_duration,
    )


def record_model_call_usage(
    usage: BudgetUsage,
    *,
    input_tokens: int,
    output_tokens: int,
    cost_usd: float,
    elapsed_seconds: float,
    review_round: bool = False,
    retry: bool = False,
    parallel_reviewers: int = 0,
) -> BudgetUsage:
    """Record observed usage even after an overrun; never erase a real bill or delay."""
    values = usage.model_dump()
    values.update({
        "model_calls_started": usage.model_calls_started + 1,
        "input_tokens_used": usage.input_tokens_used + input_tokens,
        "output_tokens_used": usage.output_tokens_used + output_tokens,
        "cost_usd_used": usage.cost_usd_used + cost_usd,
        "elapsed_seconds": usage.elapsed_seconds + elapsed_seconds,
        "review_rounds_started": usage.review_rounds_started + int(review_round),
        "retries_used": usage.retries_used + int(retry),
        "peak_parallel_reviewers": max(usage.peak_parallel_reviewers, parallel_reviewers),
    })
    return BudgetUsage.model_validate(values)


def evaluate_budget_usage(budget: ExecutionBudget, usage: BudgetUsage) -> list[str]:
    """Report observed overruns without discarding the record needed for audit."""
    issues: list[str] = []
    if usage.model_calls_started > budget.max_model_calls:
        issues.append("MODEL_CALL_BUDGET_EXCEEDED")
    if usage.tool_calls_started > budget.max_tool_calls:
        issues.append("TOOL_CALL_BUDGET_EXCEEDED")
    if usage.review_rounds_started > budget.max_review_rounds:
        issues.append("REVIEW_ROUND_BUDGET_EXCEEDED")
    if usage.retries_used > budget.max_retries:
        issues.append("RETRY_BUDGET_EXCEEDED")
    if budget.max_input_tokens is not None and usage.input_tokens_used > budget.max_input_tokens:
        issues.append("INPUT_TOKEN_BUDGET_EXCEEDED")
    if budget.max_output_tokens is not None and usage.output_tokens_used > budget.max_output_tokens:
        issues.append("OUTPUT_TOKEN_BUDGET_EXCEEDED")
    if budget.max_total_tokens is not None and usage.total_tokens_used > budget.max_total_tokens:
        issues.append("TOTAL_TOKEN_BUDGET_EXCEEDED")
    if budget.max_cost_usd is None and usage.cost_usd_used > 0:
        issues.append("COST_CEILING_NOT_CONFIGURED")
    elif budget.max_cost_usd is not None and usage.cost_usd_used > budget.max_cost_usd:
        issues.append("COST_BUDGET_EXCEEDED")
    if usage.elapsed_seconds > budget.max_wall_seconds:
        issues.append("WALL_TIME_BUDGET_EXCEEDED")
    if usage.peak_parallel_reviewers > budget.max_parallel_reviewers:
        issues.append("PARALLEL_REVIEWER_BUDGET_EXCEEDED")
    return issues


def estimate_cost_usd(
    *, input_tokens: int, output_tokens: int,
    input_rate_per_million_usd: float, output_rate_per_million_usd: float,
) -> float:
    """Calculate a quote from adapter-supplied rates; the core stores no stale price list."""
    values = (input_rate_per_million_usd, output_rate_per_million_usd)
    if input_tokens < 0 or output_tokens < 0 or any(not isfinite(x) or x < 0 for x in values):
        raise ValueError("token counts and per-million rates must be finite and non-negative")
    return (input_tokens * input_rate_per_million_usd + output_tokens * output_rate_per_million_usd) / 1_000_000

def select_execution_mode(task: TaskContext) -> tuple[ExecutionMode, str]:
    """Select the minimum execution mode from explicit task metadata.

    The policy is intentionally deterministic. It does not inspect free-form
    model reasoning or claim that a task is safe merely because it is simple.
    """
    if task.risk_level in {RiskLevel.HIGH, RiskLevel.CRITICAL}:
        return ExecutionMode.DEEP, f"Risk level {task.risk_level.value} requires DEEP review."
    if task.high_impact_domain:
        return ExecutionMode.DEEP, "A high-impact domain flag requires DEEP review."
    if task.source_conflict_detected:
        return ExecutionMode.DEEP, "Conflicting source evidence requires DEEP review."
    if task.evidence_insufficient:
        return ExecutionMode.DEEP, "Material evidence insufficiency requires DEEP review."
    if task.task_type in {TaskType.DECISION_SUPPORT, TaskType.PREDICTIVE}:
        return ExecutionMode.DEEP, f"Task type {task.task_type.value} requires DEEP review."
    if task.risk_level == RiskLevel.UNASSESSED:
        return ExecutionMode.STANDARD, "Risk is unassessed; STANDARD is the minimum permitted mode."
    if task.risk_level == RiskLevel.MODERATE or task.current_information_required:
        reasons = []
        if task.risk_level == RiskLevel.MODERATE:
            reasons.append("moderate risk")
        if task.current_information_required:
            reasons.append("current information required")
        return ExecutionMode.STANDARD, "STANDARD selected because " + " and ".join(reasons) + "."
    if task.risk_level == RiskLevel.LOW and task.task_type in {
        TaskType.FACTUAL, TaskType.EXPLANATORY, TaskType.CREATIVE
    }:
        return ExecutionMode.FAST, "LOW-risk straightforward task; FAST is sufficient."
    return ExecutionMode.STANDARD, "STANDARD selected because the task is not eligible for FAST."


RECORD_MODELS: dict[str, type[StrictRecord]] = {
    "run": Run,
    "claim": Claim,
    "evidence": Evidence,
    "link": ClaimEvidenceLink,
    "check": Check,
    "evaluation-case": EvaluationCase,
    "evaluation-matrix": EvaluationMatrix,
    "evaluation-result": EvaluationResult,
}

# Audit events are engine-generated and intentionally excluded from generic imports.
SCHEMA_MODELS: dict[str, type[StrictRecord]] = {**RECORD_MODELS, "audit-event": AuditEvent, "budget-reservation": BudgetReservation}


def record_id(record: StrictRecord) -> str:
    """Return the record's own primary key, never its parent run identifier."""
    identifiers = (
        (Run, "run_id"),
        (Claim, "claim_id"),
        (Evidence, "evidence_id"),
        (ClaimEvidenceLink, "link_id"),
        (Check, "check_id"),
        (EvaluationCase, "case_id"),
        (EvaluationMatrix, "matrix_id"),
        (EvaluationResult, "result_id"),
    )
    for model_type, field_name in identifiers:
        if isinstance(record, model_type):
            value = getattr(record, field_name)
            if field_name == "case_id":
                return f"{value}:{getattr(record, 'language')}"
            return str(value)
    raise ValueError(f"No identifier mapping for {type(record).__name__}")