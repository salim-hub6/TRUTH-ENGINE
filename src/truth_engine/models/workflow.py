from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field, field_validator, model_validator

from .base import StrictRecord, new_id, utc_now
from .enums import (
    ActionPermission, CapabilityState, ExecutionMode, FilesystemPolicy,
    HumanReviewState, ModelCallLevel, NetworkPolicy, ReviewLevel,
    RiskLevel, RunStatus, TaskType, BudgetReservationStatus,
)


class CapabilitySnapshot(StrictRecord):
    model_calls: ModelCallLevel = ModelCallLevel.NONE
    web_search: CapabilityState = CapabilityState.UNKNOWN
    file_read: CapabilityState = CapabilityState.UNKNOWN
    code_execution: CapabilityState = CapabilityState.UNKNOWN
    database_read: CapabilityState = CapabilityState.UNKNOWN
    tool_calling: CapabilityState = CapabilityState.UNKNOWN
    separate_contexts: CapabilityState = CapabilityState.UNKNOWN
    distinct_model_instances: CapabilityState = CapabilityState.UNKNOWN
    distinct_agent_instances: CapabilityState = CapabilityState.UNKNOWN
    distinct_providers: CapabilityState = CapabilityState.UNKNOWN
    human_review: HumanReviewState = HumanReviewState.UNAVAILABLE
    action_permissions: list[ActionPermission] = Field(default_factory=list)
    network_policy: NetworkPolicy = NetworkPolicy.DISABLED
    filesystem_policy: FilesystemPolicy = FilesystemPolicy.READ_ONLY_PROJECT

    @field_validator("action_permissions")
    @classmethod
    def unique_permissions(cls, value: list[ActionPermission]) -> list[ActionPermission]:
        if len(value) != len(set(value)):
            raise ValueError("action_permissions must not contain duplicates")
        return value

    @model_validator(mode="after")
    def independence_capabilities_are_consistent(self) -> "CapabilitySnapshot":
        if self.distinct_providers == CapabilityState.AVAILABLE and self.distinct_model_instances != CapabilityState.AVAILABLE:
            raise ValueError("distinct providers require distinct model instances to be available")
        if self.separate_contexts == CapabilityState.AVAILABLE and self.model_calls != ModelCallLevel.MULTIPLE:
            raise ValueError("separate contexts require MULTIPLE model calls")
        if self.distinct_model_instances == CapabilityState.AVAILABLE and self.model_calls != ModelCallLevel.MULTIPLE:
            raise ValueError("distinct model instances require MULTIPLE model calls")
        if self.distinct_agent_instances == CapabilityState.AVAILABLE:
            if self.model_calls != ModelCallLevel.MULTIPLE or self.separate_contexts != CapabilityState.AVAILABLE:
                raise ValueError("distinct agent instances require MULTIPLE calls and separate contexts")
        if self.distinct_providers == CapabilityState.AVAILABLE and self.model_calls != ModelCallLevel.MULTIPLE:
            raise ValueError("distinct providers require MULTIPLE model calls")
        return self


class TaskContext(StrictRecord):
    task_id: str = Field(default_factory=lambda: new_id("task"), pattern=r"^task_[a-f0-9]{32}$")
    task_type: TaskType
    user_language: str = Field(min_length=2, max_length=16)
    output_language: str = Field(min_length=2, max_length=16)
    risk_level: RiskLevel = RiskLevel.UNASSESSED
    current_information_required: bool = False
    high_impact_domain: bool = False
    source_conflict_detected: bool = False
    evidence_insufficient: bool = False


class ExecutionBudget(StrictRecord):
    """Hard per-run limits. A missing cost ceiling authorizes no paid calls."""

    max_model_calls: int = Field(default=2, ge=0, le=100)
    max_review_rounds: int = Field(default=1, ge=0, le=20)
    max_tool_calls: int = Field(default=0, ge=0, le=1000)
    max_wall_seconds: int = Field(default=45, ge=1, le=86400)
    max_call_seconds: int = Field(default=30, ge=1, le=3600)
    max_input_tokens: int | None = Field(default=8000, ge=1)
    max_output_tokens: int | None = Field(default=2000, ge=1)
    max_total_tokens: int | None = Field(default=10000, ge=1)
    max_cost_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    max_retries: int = Field(default=0, ge=0, le=5)
    max_parallel_reviewers: int = Field(default=0, ge=0, le=5)

    @model_validator(mode="after")
    def call_timeout_fits_run_budget(self) -> "ExecutionBudget":
        if self.max_call_seconds > self.max_wall_seconds:
            raise ValueError("max_call_seconds cannot exceed max_wall_seconds")
        if self.max_total_tokens is not None and self.max_input_tokens is not None and self.max_output_tokens is not None:
            if self.max_total_tokens > self.max_input_tokens + self.max_output_tokens:
                raise ValueError("max_total_tokens cannot exceed max_input_tokens + max_output_tokens")
        return self


class BudgetUsage(StrictRecord):
    """Observed usage; over-budget outcomes remain recordable for audit."""

    model_calls_started: int = Field(default=0, ge=0)
    tool_calls_started: int = Field(default=0, ge=0)
    review_rounds_started: int = Field(default=0, ge=0)
    retries_used: int = Field(default=0, ge=0)
    input_tokens_used: int = Field(default=0, ge=0)
    output_tokens_used: int = Field(default=0, ge=0)
    cost_usd_used: float = Field(default=0, ge=0, allow_inf_nan=False)
    elapsed_seconds: float = Field(default=0, ge=0, allow_inf_nan=False)
    peak_parallel_reviewers: int = Field(default=0, ge=0)

    @property
    def total_tokens_used(self) -> int:
        return self.input_tokens_used + self.output_tokens_used


class ObservedModelCallUsage(StrictRecord):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_usd: float = Field(ge=0, allow_inf_nan=False)
    elapsed_seconds: float = Field(ge=0, allow_inf_nan=False)


class BudgetReservation(StrictRecord):
    """Atomic reservation for one prospective provider request."""

    reservation_id: str = Field(default_factory=lambda: new_id("budget"), pattern=r"^budget_[a-f0-9]{32}$")
    run_id: str = Field(pattern=r"^run_[a-f0-9]{32}$")
    request_key: str = Field(min_length=8, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$")
    status: BudgetReservationStatus = BudgetReservationStatus.RESERVED
    estimated_input_tokens: int = Field(ge=0)
    reserved_output_tokens: int = Field(ge=1)
    estimated_cost_usd: float = Field(ge=0, allow_inf_nan=False)
    pricing_source: str = Field(min_length=1, max_length=512)
    estimated_duration_seconds: float = Field(gt=0, allow_inf_nan=False)
    review_round: bool = False
    retry: bool = False
    active_parallel_reviewers: int = Field(default=0, ge=0, le=5)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    release_reason: str | None = Field(default=None, max_length=1000)
    actual_usage: ObservedModelCallUsage | None = None

    @model_validator(mode="after")
    def reservation_state_is_consistent(self) -> "BudgetReservation":
        if self.updated_at < self.created_at:
            raise ValueError("updated_at must be greater than or equal to created_at")
        if self.status == BudgetReservationStatus.RELEASED:
            if not self.release_reason:
                raise ValueError("released reservations require a release_reason")
            if self.actual_usage is not None:
                raise ValueError("released reservations cannot contain actual_usage")
        if self.status == BudgetReservationStatus.CONSUMED:
            if self.actual_usage is None:
                raise ValueError("consumed reservations require actual_usage")
            if self.release_reason is not None:
                raise ValueError("consumed reservations cannot contain a release_reason")
        if self.status == BudgetReservationStatus.RESERVED and (self.release_reason or self.actual_usage is not None):
            raise ValueError("active reservations cannot contain release_reason or actual_usage")
        return self


class ExecutionContext(StrictRecord):
    @model_validator(mode="before")
    @classmethod
    def apply_mode_specific_budget_defaults(cls, values: Any) -> Any:
        if not isinstance(values, dict):
            return values
        mode_value = values.get("mode", ExecutionMode.STANDARD)
        mode = mode_value if isinstance(mode_value, ExecutionMode) else ExecutionMode(mode_value)
        supplied = values.get("budget")
        if isinstance(supplied, ExecutionBudget):
            supplied_values = supplied.model_dump()
        elif isinstance(supplied, dict):
            supplied_values = supplied
        else:
            supplied_values = {}
        from .policies import default_execution_budget
        defaults = default_execution_budget(mode).model_dump()
        defaults.update(supplied_values)
        values["budget"] = defaults
        return values

    capability_snapshot: CapabilitySnapshot = Field(default_factory=CapabilitySnapshot)
    mode: ExecutionMode = ExecutionMode.STANDARD
    mode_selection_rationale: str = Field(default="Defaulted to STANDARD until task signals are assessed.", min_length=1, max_length=500)
    review_level: ReviewLevel = ReviewLevel.NOT_EXECUTED
    activated_modules: list[str] = Field(default_factory=list)
    tools_available: list[str] = Field(default_factory=list)
    tools_invoked: list[str] = Field(default_factory=list)
    budget: ExecutionBudget = Field(default_factory=ExecutionBudget)
    usage: BudgetUsage = Field(default_factory=BudgetUsage)

    @field_validator("activated_modules", "tools_available", "tools_invoked")
    @classmethod
    def execution_lists_are_unique(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("execution module/tool lists must not contain duplicates")
        return value

    @model_validator(mode="after")
    def execution_claims_match_capabilities(self) -> "ExecutionContext":
        if self.tools_invoked and self.capability_snapshot.tool_calling != CapabilityState.AVAILABLE:
            raise ValueError("tools cannot be invoked unless tool_calling is AVAILABLE")
        mode_limits = {
            ExecutionMode.FAST: {"rounds": 0, "calls": 1, "reviewers": 0, "retries": 0},
            ExecutionMode.STANDARD: {"rounds": 1, "calls": 2, "reviewers": 0, "retries": 0},
            ExecutionMode.DEEP: {"rounds": 4, "calls": 5, "reviewers": 2, "retries": 1},
        }
        limits = mode_limits[self.mode]
        for field_name, limit_name, label in (
            ("max_review_rounds", "rounds", "review round(s)"),
            ("max_model_calls", "calls", "model call(s)"),
            ("max_parallel_reviewers", "reviewers", "parallel reviewer(s)"),
            ("max_retries", "retries", "retry attempt(s)"),
        ):
            actual = getattr(self.budget, field_name)
            maximum = limits[limit_name]
            if actual > maximum:
                raise ValueError(f"{self.mode.value} mode permits at most {maximum} {label}")
        unavailable = set(self.tools_invoked) - set(self.tools_available)
        if unavailable:
            raise ValueError(f"tools_invoked contains tools not declared available: {sorted(unavailable)}")
        if self.review_level == ReviewLevel.LEVEL_0_SIMULATED:
            if self.capability_snapshot.model_calls != ModelCallLevel.SINGLE:
                raise ValueError("LEVEL_0_SIMULATED requires exactly one model call")
        if self.review_level == ReviewLevel.LEVEL_1_SEPARATE_CALLS:
            if self.capability_snapshot.model_calls != ModelCallLevel.MULTIPLE:
                raise ValueError("LEVEL_1_SEPARATE_CALLS requires MULTIPLE model calls")
        if self.review_level == ReviewLevel.LEVEL_2_SEPARATE_AGENTS_OR_MODELS:
            if self.capability_snapshot.model_calls != ModelCallLevel.MULTIPLE:
                raise ValueError("LEVEL_2 requires MULTIPLE model calls")
            if self.capability_snapshot.separate_contexts != CapabilityState.AVAILABLE:
                raise ValueError("LEVEL_2 requires separate_contexts to be AVAILABLE")
            if not (
                self.capability_snapshot.distinct_model_instances == CapabilityState.AVAILABLE
                or self.capability_snapshot.distinct_agent_instances == CapabilityState.AVAILABLE
            ):
                raise ValueError("LEVEL_2 requires distinct model instances or distinct agent instances")
        return self


class ModelContext(StrictRecord):
    provider: str | None = None
    requested_model: str | None = None
    returned_model: str | None = None
    model_snapshot: str | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    request_ids: list[str] = Field(default_factory=list)


class Run(StrictRecord):
    run_id: str = Field(default_factory=lambda: new_id("run"), pattern=r"^run_[a-f0-9]{32}$")
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    project_id: str = Field(default="truth-engine", min_length=1, max_length=128)
    protocol_version: str = Field(default="5.0.0-draft", min_length=1, max_length=64)
    protocol_commit: str | None = Field(default=None, pattern=r"^(?:[a-f0-9]{40}|[a-f0-9]{64})$")
    protocol_hashes: dict[str, str] = Field(default_factory=dict)
    task: TaskContext
    execution: ExecutionContext = Field(default_factory=ExecutionContext)
    model: ModelContext = Field(default_factory=ModelContext)
    result_ref: str | None = None
    status: RunStatus = RunStatus.CREATED
    stop_reason: str | None = None

    @model_validator(mode="after")
    def timestamps_consistent(self) -> "Run":
        if self.updated_at < self.created_at:
            raise ValueError("updated_at must be greater than or equal to created_at")
        if self.execution.capability_snapshot.model_calls == ModelCallLevel.NONE:
            if any((self.model.provider, self.model.requested_model, self.model.returned_model, self.model.model_snapshot)):
                raise ValueError("model identifiers cannot be set when model_calls is NONE")
            if self.model.request_ids:
                raise ValueError("request_ids cannot be set when model_calls is NONE")
        elif not (self.model.provider or self.model.requested_model or self.model.returned_model):
            raise ValueError("a model identifier or provider is required when model calls are recorded")
        return self