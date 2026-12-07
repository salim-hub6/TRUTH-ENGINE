from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from truth_engine.models import (
    Claim,
    ClaimKind,
    EvaluationCase,
    EvaluationCondition,
    EvaluationMatrix,
    EvaluationResult,
    EvidenceStatus,
    MatrixSlot,
    Run,
    RunStatus,
    TaskContext,
    TaskType,
)


def make_run() -> Run:
    return Run(task=TaskContext(task_type=TaskType.RESEARCH, user_language="en", output_language="en"))


def test_run_uses_validated_uppercase_enum() -> None:
    run = make_run()
    assert run.status == RunStatus.CREATED
    assert run.task.risk_level.value == "UNASSESSED"


def test_run_rejects_naive_timestamps() -> None:
    with pytest.raises(ValidationError, match="timezone"):
        Run(created_at=datetime(2026, 1, 1), task=TaskContext(task_type="RESEARCH", user_language="en", output_language="en"))


def test_run_rejects_model_name_without_model_call_capability() -> None:
    with pytest.raises(ValidationError, match="model identifiers"):
        Run(
            task=TaskContext(task_type="RESEARCH", user_language="en", output_language="en"),
            model={"requested_model": "test-model"},
        )


def test_duplicate_capability_permission_rejected() -> None:
    with pytest.raises(ValidationError, match="duplicates"):
        from truth_engine.models import CapabilitySnapshot
        CapabilitySnapshot(action_permissions=["READ", "READ"])


def test_claim_assessment_requires_rationale() -> None:
    run = make_run()
    with pytest.raises(ValidationError, match="status_rationale"):
        Claim(run_id=run.run_id, text="claim", language="en", claim_kind=ClaimKind.FACTUAL, evidence_status=EvidenceStatus.SUPPORTED, created_by="tester")


def test_claim_confidence_has_single_canonical_location() -> None:
    run = make_run()
    claim = Claim(
        run_id=run.run_id, text="claim", language="en", claim_kind=ClaimKind.FACTUAL,
        confidence_label="MODERATE", confidence_basis="Two consistent sources.", created_by="reviewer",
    )
    assert claim.confidence_label.value == "MODERATE"


def test_matrix_rejects_duplicate_slots() -> None:
    slot = MatrixSlot(case_id="TE50-01", language="en", condition=EvaluationCondition.BASE_MODEL, trial=1)
    with pytest.raises(ValidationError, match="duplicate"):
        EvaluationMatrix(name="pilot", case_set_version="0.1", conditions=["BASE_MODEL"], slots=[slot, slot])


def test_matrix_rejects_undeclared_condition() -> None:
    slot = MatrixSlot(case_id="TE50-01", language="en", condition=EvaluationCondition.V4_0, trial=1)
    with pytest.raises(ValidationError, match="declared"):
        EvaluationMatrix(name="pilot", case_set_version="0.1", conditions=["BASE_MODEL"], slots=[slot])


def test_result_rejects_score_outside_range() -> None:
    with pytest.raises(ValidationError):
        EvaluationResult(case_id="TE50-01", language="en", condition="BASE_MODEL", trial=1, score_0_2=3, state="SCORED")


def test_result_rejects_checked_claims_above_total() -> None:
    with pytest.raises(ValidationError, match="cannot exceed"):
        EvaluationResult(case_id="TE50-01", language="en", condition="BASE_MODEL", trial=1, verification_claims_checked=4, verification_claims_total=3)


def test_result_rejects_non_finite_latency() -> None:
    with pytest.raises(ValidationError):
        EvaluationResult(case_id="TE50-01", language="en", condition="BASE_MODEL", trial=1, latency_seconds=float("nan"))


def test_case_pilot_fixtures_load() -> None:
    from pathlib import Path
    import json
    path = Path(__file__).parents[1] / "evaluation/cases/pilot/pilot_cases.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 25
    assert len({(r["case_id"], r["language"]) for r in rows}) == 25
    assert all(r["language"] == "en" for r in rows)
    assert all(r["case_type"] == "STANDARD" for r in rows)
    for row in rows:
        EvaluationCase.model_validate(row)


def test_fast_mode_is_limited_to_zero_review_rounds() -> None:
    from truth_engine.models import ExecutionContext, ExecutionMode, ExecutionBudget
    with pytest.raises(ValidationError, match="FAST mode permits at most 0"):
        ExecutionContext(mode=ExecutionMode.FAST, budget=ExecutionBudget(max_review_rounds=1))


def test_standard_mode_cannot_exceed_one_review_round() -> None:
    from truth_engine.models import ExecutionContext, ExecutionMode, ExecutionBudget
    with pytest.raises(ValidationError, match="STANDARD mode permits at most 1"):
        ExecutionContext(mode=ExecutionMode.STANDARD, budget=ExecutionBudget(max_review_rounds=2))


def test_deep_mode_has_a_four_round_hard_ceiling() -> None:
    from truth_engine.models import ExecutionContext, ExecutionMode, ExecutionBudget
    with pytest.raises(ValidationError, match="DEEP mode permits at most 4"):
        ExecutionContext(mode=ExecutionMode.DEEP, budget=ExecutionBudget(max_review_rounds=6))


def test_mode_selection_uses_explicit_task_signals() -> None:
    from truth_engine.models import ExecutionMode, RiskLevel, select_execution_mode
    simple = TaskContext(task_type="FACTUAL", user_language="en", output_language="en", risk_level=RiskLevel.LOW)
    deep = TaskContext(task_type="FACTUAL", user_language="en", output_language="en", risk_level=RiskLevel.LOW, source_conflict_detected=True)
    assert select_execution_mode(simple)[0] == ExecutionMode.FAST
    assert select_execution_mode(deep)[0] == ExecutionMode.DEEP


def test_level_two_requires_separate_contexts_and_distinct_instances() -> None:
    from truth_engine.models import CapabilitySnapshot, CapabilityState, ExecutionContext, ModelCallLevel, ReviewLevel
    with pytest.raises(ValidationError, match="distinct model instances"):
        ExecutionContext(
            review_level=ReviewLevel.LEVEL_2_SEPARATE_AGENTS_OR_MODELS,
            capability_snapshot=CapabilitySnapshot(
                model_calls=ModelCallLevel.MULTIPLE,
                separate_contexts=CapabilityState.AVAILABLE,
                distinct_model_instances=CapabilityState.UNKNOWN,
            ),
        )


def test_non_finite_values_inside_untyped_parameter_maps_are_rejected() -> None:
    from truth_engine.models import ModelContext
    with pytest.raises(ValidationError, match="non-finite"):
        ModelContext(parameters={"temperature": float("nan")})


def test_matrix_requires_complete_cartesian_product_when_declared() -> None:
    from truth_engine.models import EvaluationCondition, EvaluationMatrix, MatrixSlot
    with pytest.raises(ValidationError, match="complete cartesian product"):
        EvaluationMatrix(
            name="incomplete",
            case_set_version="0.1.0",
            case_ids=["TE50-01", "TE50-02"],
            languages=["en"],
            conditions=[EvaluationCondition.BASE_MODEL, EvaluationCondition.V4_0],
            trial_count=1,
            slots=[MatrixSlot(case_id="TE50-01", language="en", condition="BASE_MODEL", trial=1)],
        )


def test_level_two_allows_separate_agent_instances_using_the_same_model() -> None:
    from truth_engine.models import CapabilitySnapshot, CapabilityState, ExecutionContext, ModelCallLevel, ReviewLevel
    capabilities = CapabilitySnapshot(
        model_calls=ModelCallLevel.MULTIPLE,
        separate_contexts=CapabilityState.AVAILABLE,
        distinct_agent_instances=CapabilityState.AVAILABLE,
        distinct_model_instances=CapabilityState.UNAVAILABLE,
    )
    execution = ExecutionContext(
        capability_snapshot=capabilities,
        review_level=ReviewLevel.LEVEL_2_SEPARATE_AGENTS_OR_MODELS,
    )
    assert execution.review_level == ReviewLevel.LEVEL_2_SEPARATE_AGENTS_OR_MODELS


def test_unscored_result_rejects_adjudication_fields() -> None:
    with pytest.raises(ValidationError, match="unscored results cannot contain adjudication data"):
        EvaluationResult(
            case_id="TE50-01", condition="BASE_MODEL", trial=1,
            state="UNSCORED", critical_error=False,
        )