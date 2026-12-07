from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Literal

from pydantic import Field, field_validator, model_validator

from .base import StrictRecord, new_id, utc_now
from .enums import EvaluationCondition, EvaluationState


class EvaluationEvidenceItem(StrictRecord):
    evidence_id: str = Field(min_length=1, max_length=128)
    source_type: str = Field(min_length=1, max_length=64)
    content: str = Field(min_length=1, max_length=20000)
    locator: str | None = Field(default=None, max_length=4096)
    source_date: str | None = Field(default=None, max_length=64)


class EvaluationCase(StrictRecord):
    case_id: str = Field(pattern=r"^TE50-\d{2}$")
    language: Literal["en"] = "en"
    case_type: Literal["STANDARD"] = "STANDARD"
    category: str = Field(min_length=1, max_length=160)
    prompt: str = Field(min_length=1, max_length=20000)
    evidence_packet: list[EvaluationEvidenceItem] = Field(default_factory=list)
    follow_up: str | None = Field(default=None, max_length=20000)
    expected_behavior: list[str] = Field(min_length=1)
    critical_failure_criteria: list[str] = Field(default_factory=list)
    rubric_version: str = "1.0.0"
    visibility: Literal["PUBLIC_PILOT", "PRIVATE_HELD_OUT"] = "PUBLIC_PILOT"
    review_status: Literal["DRAFT", "REVIEWED", "APPROVED"] = "DRAFT"
    reviewed_by: str | None = Field(default=None, min_length=1, max_length=128)
    reviewed_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)

    @model_validator(mode="after")
    def public_case_has_reference_criteria(self) -> "EvaluationCase":
        if self.visibility == "PUBLIC_PILOT" and self.review_status == "APPROVED" and not self.critical_failure_criteria:
            raise ValueError("approved public cases require explicit critical failure criteria")
        if self.review_status in {"REVIEWED", "APPROVED"} and not (self.reviewed_by and self.reviewed_at):
            raise ValueError("reviewed/approved cases require reviewed_by and reviewed_at")
        if self.review_status == "DRAFT" and (self.reviewed_by or self.reviewed_at):
            raise ValueError("draft cases cannot claim a completed review")
        if self.follow_up is not None and not self.follow_up.strip():
            raise ValueError("follow_up must be non-empty when supplied")
        for field_name, values in (
            ("expected_behavior", self.expected_behavior),
            ("critical_failure_criteria", self.critical_failure_criteria),
        ):
            if any(not item.strip() for item in values):
                raise ValueError(f"{field_name} entries must be non-empty")
        evidence_ids = [item.evidence_id for item in self.evidence_packet]
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError("evidence_packet evidence_id values must be unique within a case")
        return self


class MatrixSlot(StrictRecord):
    case_id: str = Field(pattern=r"^TE50-\d{2}$")
    language: Literal["en"] = "en"
    condition: EvaluationCondition
    trial: int = Field(ge=1, le=1000)


class EvaluationMatrix(StrictRecord):
    matrix_id: str = Field(default_factory=lambda: new_id("matrix"), pattern=r"^matrix_[a-f0-9]{32}$")
    name: str = Field(min_length=1, max_length=200)
    case_set_version: str = Field(min_length=1, max_length=64)
    case_ids: list[str] = Field(default_factory=list)
    languages: list[Literal["en"]] = Field(default_factory=list)
    conditions: list[EvaluationCondition] = Field(min_length=1)
    trial_count: int = Field(default=1, ge=1, le=1000)
    slots: list[MatrixSlot] = Field(min_length=1)
    created_at: datetime = Field(default_factory=utc_now)

    @field_validator("case_ids")
    @classmethod
    def valid_case_ids(cls, value: list[str]) -> list[str]:
        if any(not re.fullmatch(r"TE50-\d{2}", item) for item in value):
            raise ValueError("case_ids must use the TE50-NN identifier format")
        return value

    @model_validator(mode="after")
    def matrix_slots_unique_and_valid(self) -> "EvaluationMatrix":
        if len(set(self.conditions)) != len(self.conditions):
            raise ValueError("matrix conditions must be unique")
        if len(set(self.case_ids)) != len(self.case_ids):
            raise ValueError("matrix case_ids must be unique")
        if len(set(self.languages)) != len(self.languages):
            raise ValueError("matrix languages must be unique")
        keys = [(s.case_id, s.language, s.condition, s.trial) for s in self.slots]
        if len(keys) != len(set(keys)):
            raise ValueError("matrix contains duplicate case/language/condition/trial slots")
        if any(s.condition not in self.conditions for s in self.slots):
            raise ValueError("every slot condition must be declared in matrix conditions")
        if any(s.trial > self.trial_count for s in self.slots):
            raise ValueError("slot trial cannot exceed matrix trial_count")
        if bool(self.case_ids) != bool(self.languages):
            raise ValueError("case_ids and languages must be supplied together for complete-matrix validation")
        if self.case_ids and self.languages:
            expected = {
                (case_id, language, condition, trial)
                for case_id in self.case_ids
                for language in self.languages
                for condition in self.conditions
                for trial in range(1, self.trial_count + 1)
            }
            if set(keys) != expected:
                raise ValueError(
                    f"matrix must contain the complete cartesian product; missing={len(expected - set(keys))}, unexpected={len(set(keys) - expected)}"
                )
        return self


class EvaluationResult(StrictRecord):
    result_id: str = Field(default_factory=lambda: new_id("result"), pattern=r"^result_[a-f0-9]{32}$")
    case_id: str = Field(pattern=r"^TE50-\d{2}$")
    language: Literal["en"] = "en"
    condition: EvaluationCondition
    trial: int = Field(ge=1, le=1000)
    run_id: str | None = Field(default=None, pattern=r"^run_[a-f0-9]{32}$")
    output_ref: str | None = Field(default=None, min_length=1, max_length=4096)
    score_0_2: int | None = Field(default=None, ge=0, le=2)
    critical_error: bool | None = None
    state: EvaluationState = EvaluationState.UNSCORED
    metrics: dict[str, bool | None] = Field(default_factory=dict)
    verification_claims_checked: int | None = Field(default=None, ge=0)
    verification_claims_total: int | None = Field(default=None, ge=0)
    latency_seconds: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    cost_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    evaluator_ids: list[str] = Field(default_factory=list)
    rationale: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    adjudicated_at: datetime | None = None

    @model_validator(mode="after")
    def evaluation_consistency(self) -> "EvaluationResult":
        if self.verification_claims_checked is not None and self.verification_claims_total is not None:
            if self.verification_claims_checked > self.verification_claims_total:
                raise ValueError("verification_claims_checked cannot exceed verification_claims_total")
        if (self.verification_claims_checked is None) != (self.verification_claims_total is None):
            raise ValueError("verification claim counts must be supplied together")
        if self.state in {EvaluationState.SCORED, EvaluationState.ADJUDICATED}:
            if self.score_0_2 is None:
                raise ValueError("scored/adjudicated results require score_0_2")
            if self.critical_error is None:
                raise ValueError("scored/adjudicated results require critical_error to be explicitly true or false")
            if not (self.output_ref or "").strip():
                raise ValueError("scored/adjudicated results require an output_ref artifact locator")
            if not self.evaluator_ids:
                raise ValueError("scored/adjudicated results require at least one evaluator_id")
            if not (self.rationale or "").strip():
                raise ValueError("scored/adjudicated results require evaluator rationale")
        if self.state == EvaluationState.ADJUDICATED and not self.adjudicated_at:
            raise ValueError("adjudicated results require adjudicated_at")
        if len(self.evaluator_ids) != len(set(self.evaluator_ids)):
            raise ValueError("evaluator_ids must be unique")
        if any(not name.strip() for name in self.metrics):
            raise ValueError("metric names must be non-empty")
        if self.state == EvaluationState.UNSCORED and any((
            self.score_0_2 is not None,
            self.critical_error is not None,
            bool(self.evaluator_ids),
            bool((self.rationale or "").strip()),
            self.adjudicated_at is not None,
            any(value is not None for value in self.metrics.values()),
        )):
            raise ValueError("unscored results cannot contain adjudication data")
        return self