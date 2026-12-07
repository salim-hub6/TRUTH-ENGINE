from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import Field, model_validator

from .base import StrictRecord, new_id, utc_now
from .enums import (
    AuthenticityStatus, AuditEventType, CheckOrigin, CheckStatus, CheckType,
    ClaimKind, ConfidenceLabel, EntailmentAssessment, EvidenceDirection,
    EvidenceStatus, FreshnessStatus, Materiality, ReviewMethod, ScopeMatch,
    SourceType,
)


class ClaimScope(StrictRecord):
    entity_or_population: str | None = None
    jurisdiction: str | None = None
    timeframe: str | None = None
    units: str | None = None
    definitions: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)


class Claim(StrictRecord):
    claim_id: str = Field(default_factory=lambda: new_id("claim"), pattern=r"^claim_[a-f0-9]{32}$")
    run_id: str = Field(pattern=r"^run_[a-f0-9]{32}$")
    text: str = Field(min_length=1, max_length=20000)
    normalized_proposition: str | None = Field(default=None, max_length=20000)
    language: str = Field(min_length=2, max_length=16)
    scope: ClaimScope = Field(default_factory=ClaimScope)
    claim_kind: ClaimKind
    evidence_status: EvidenceStatus = EvidenceStatus.NOT_ASSESSED
    status_rationale: str | None = None
    materiality: Materiality = Materiality.UNKNOWN
    materiality_rationale: str | None = None
    confidence_label: ConfidenceLabel = ConfidenceLabel.NOT_ASSESSABLE
    confidence_basis: str | None = None
    source_span: str | None = None
    origin_ref: str | None = None
    created_by: str = Field(min_length=1, max_length=128)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    supersedes_claim_id: str | None = Field(default=None, pattern=r"^claim_[a-f0-9]{32}$")

    @model_validator(mode="after")
    def rationale_for_assessment(self) -> "Claim":
        if self.evidence_status != EvidenceStatus.NOT_ASSESSED and not (self.status_rationale or "").strip():
            raise ValueError("status_rationale is required once evidence_status is assessed")
        if self.confidence_label != ConfidenceLabel.NOT_ASSESSABLE and not (self.confidence_basis or "").strip():
            raise ValueError("confidence_basis is required for an assessable confidence label")
        if self.updated_at < self.created_at:
            raise ValueError("updated_at must be greater than or equal to created_at")
        return self


class Evidence(StrictRecord):
    evidence_id: str = Field(default_factory=lambda: new_id("evidence"), pattern=r"^evidence_[a-f0-9]{32}$")
    run_id: str = Field(pattern=r"^run_[a-f0-9]{32}$")
    source_title: str = Field(min_length=1, max_length=500)
    source_type: SourceType
    publisher_or_origin: str = Field(min_length=1, max_length=500)
    locator: str = Field(min_length=1, max_length=4096)
    published_at: datetime | None = None
    event_or_effective_at: datetime | None = None
    accessed_at: datetime | None = None
    supporting_passage_or_data_ref: str | None = Field(default=None, max_length=4096)
    method_and_scope: str | None = None
    limitations: list[str] = Field(default_factory=list)
    access_limit: str | None = None
    dependency_group: str | None = Field(default=None, max_length=256)
    authenticity_status: AuthenticityStatus = AuthenticityStatus.NOT_CHECKED
    freshness_status: FreshnessStatus = FreshnessStatus.NOT_ASSESSED
    retrieval_method: str = Field(default="MANUAL", min_length=1, max_length=64)
    retrieval_tool_id: str | None = None
    retrieved_content_hash: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    content_type: str | None = None
    data_classification: Literal["PUBLIC", "INTERNAL", "CONFIDENTIAL", "SENSITIVE"] = "PUBLIC"
    created_at: datetime = Field(default_factory=utc_now)


class ClaimEvidenceLink(StrictRecord):
    link_id: str = Field(default_factory=lambda: new_id("cel"), pattern=r"^cel_[a-f0-9]{32}$")
    run_id: str = Field(pattern=r"^run_[a-f0-9]{32}$")
    claim_id: str = Field(pattern=r"^claim_[a-f0-9]{32}$")
    evidence_id: str = Field(pattern=r"^evidence_[a-f0-9]{32}$")
    direction: EvidenceDirection
    entailment_assessment: EntailmentAssessment = EntailmentAssessment.NOT_ASSESSED
    scope_match: ScopeMatch = ScopeMatch.NOT_ASSESSED
    review_method: ReviewMethod
    reviewer_id: str | None = None
    rationale: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    reviewed_at: datetime | None = None

    @model_validator(mode="after")
    def reviewed_fields(self) -> "ClaimEvidenceLink":
        if self.review_method in {ReviewMethod.LOCAL_USER_ATTESTATION, ReviewMethod.HUMAN_REVIEW, ReviewMethod.EXTERNAL_EXPERT} and not self.reviewer_id:
            raise ValueError("reviewer_id is required for human/expert review")
        if self.review_method in {ReviewMethod.LOCAL_USER_ATTESTATION, ReviewMethod.HUMAN_REVIEW, ReviewMethod.EXTERNAL_EXPERT} and not self.reviewed_at:
            raise ValueError("reviewed_at is required for completed human/expert review")
        if self.reviewed_at and not self.rationale:
            raise ValueError("rationale is required when reviewed_at is supplied")
        return self


class Check(StrictRecord):
    check_id: str = Field(default_factory=lambda: new_id("check"), pattern=r"^check_[a-f0-9]{32}$")
    run_id: str = Field(pattern=r"^run_[a-f0-9]{32}$")
    subject_type: Literal["RUN", "CLAIM", "EVIDENCE", "LINK"]
    subject_id: str = Field(min_length=1, max_length=128)
    check_type: CheckType
    method: str = Field(min_length=1, max_length=128)
    expected_condition: str | None = None
    actual_result: str | None = None
    status: CheckStatus
    failure_code: str | None = Field(default=None, pattern=r"^[A-Z0-9_]{2,64}$")
    evidence_refs: list[str] = Field(default_factory=list)
    performed_by: str = Field(min_length=1, max_length=128)
    performed_at: datetime = Field(default_factory=utc_now)
    origin: CheckOrigin = CheckOrigin.IMPORTED
    validator_id: str | None = None

    @model_validator(mode="after")
    def failure_code_consistent(self) -> "Check":
        if self.status == CheckStatus.FAILED and not self.failure_code:
            raise ValueError("failure_code is required for failed checks")
        if self.origin == CheckOrigin.ENGINE_VALIDATOR and not self.validator_id:
            raise ValueError("validator_id is required for engine-generated checks")
        if self.origin != CheckOrigin.ENGINE_VALIDATOR and self.validator_id:
            raise ValueError("validator_id is reserved for engine-generated checks")
        return self


class AuditEvent(StrictRecord):
    event_id: str = Field(default_factory=lambda: new_id("event"), pattern=r"^event_[a-f0-9]{32}$")
    sequence: int = Field(ge=1)
    run_id: str | None = Field(default=None, pattern=r"^run_[a-f0-9]{32}$")
    actor_id: str = Field(min_length=1, max_length=128)
    event_type: AuditEventType
    occurred_at: datetime = Field(default_factory=utc_now)
    payload: dict[str, Any] = Field(default_factory=dict)
    previous_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    event_hash: str = Field(pattern=r"^[a-f0-9]{64}$")