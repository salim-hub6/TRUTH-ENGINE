# TRUTH ENGINE v5.0 — Architecture & Implementation Specification

**Specification version:** v0.8  
**Document:** Part 2 — Data contracts, module interfaces, deterministic validators and state machine  
**Status:** Draft implementation candidate; not a stable release  
**Normative language:** The keywords MUST, MUST NOT, SHOULD, SHOULD NOT and MAY express requirement strength.  
**Canonical index:** `TRUTH_ENGINE_v5.0_ARCHITECTURE_IMPLEMENTATION_SPECIFICATION_v0.8.md`

---

## 5. Canonical data model and schemas

### 5.1 General rules

- The first implementation SHOULD use Pydantic v2 models as the Python source of truth and generate JSON Schema for MCP/API interoperability. Generated schemas MUST be tested against the model definitions; do not hand-maintain duplicate field definitions. This is a provisional stack decision for the Python-first implementation, subject to dependency review.
- All persisted records MUST include `schema_version`, stable IDs, and timestamps in UTC ISO 8601 format.
- Machine-readable records SHOULD use JSON or JSONL. Human-authored protocol and documentation remain Markdown.
- IDs MUST be stable within a project and must not be derived from display labels alone.
- Raw source material SHOULD be stored separately from normalized metadata; store content hashes and access-controlled references.
- Missing, unknown, not applicable, not checked, and failed are distinct states. Empty values MUST NOT be silently converted to zero or false.
- Canonical records MUST preserve provenance and must not be overwritten by a later model response without an audit event.

### 5.2 Common enumerations

**Claim kind (what sort of proposition is being assessed)**

- `OBSERVATION`, `FACTUAL`, `QUANTITATIVE`, `CAUSAL`, `PREDICTIVE`, `INTERPRETIVE`, `NORMATIVE`, `INFERENCE`, `HYPOTHESIS`, `OPINION`, `MIXED`.

**Evidence assessment status (what the current evidence supports)**

- `NOT_ASSESSED`: no assessment has yet been performed.
- `SUPPORTED`: the available evidence supports the claim within the recorded scope.
- `PARTIALLY_SUPPORTED`: only a narrower or qualified version is supported.
- `CONTRADICTED`: adequate evidence conflicts with the claim within the same scope and time.
- `UNKNOWN`: evidence is insufficient to assess.
- `UNVERIFIABLE_HERE`: the current environment lacks the access or capability to check it.
- `OUTDATED`: the claim may have been supported historically, but the available evidence does not establish its current validity.
- `NOT_APPLICABLE`: evidence assessment is not applicable to this record (for example, a purely normative preference), with rationale required.

`INFERENCE` and `HYPOTHESIS` are claim kinds, not evidence-status values. `UNKNOWN`, `UNVERIFIABLE_HERE`, and `CONTRADICTED` MUST NOT be collapsed. An inference may be supported, partially supported, contradicted, or unknown depending on its premises and reasoning.

**Run lifecycle status:** `CREATED`, `INTAKE_VALIDATED`, `CLAIMS_REGISTERED`, `EVIDENCE_COLLECTED`, `CHECKS_RUNNING`, `ADJUDICATED`, `REPORTED`, `BLOCKED`, `ABORTED`, `FAILED`, `PARTIAL`, `AWAITING_APPROVAL`. Transitions are constrained by §7.3. The sample record MUST use one of these exact values.

**Evidence direction:** `SUPPORTS`, `CHALLENGES`, `CONTEXTUALIZES`, `NEUTRAL`, `MIXED`.

**Risk level:** `UNASSESSED`, `LOW`, `MODERATE`, `HIGH`, `CRITICAL`. **Model call level:** `NONE`, `SINGLE`, `MULTIPLE`. **Entailment assessment:** `NOT_ASSESSED`, `FULL`, `PARTIAL`, `NONE`, `CONTRADICTORY`, `NOT_APPLICABLE`. **Scope match:** `NOT_ASSESSED`, `MATCH`, `PARTIAL`, `MISMATCH`.

**Confidence label:** `HIGH`, `MODERATE`, `LOW`, `NOT_ASSESSABLE`. This is qualitative unless empirically calibrated for the specific task/model/domain.

**Check status:** `NOT_STARTED`, `IN_PROGRESS`, `PASSED`, `FAILED`, `BLOCKED`, `NOT_APPLICABLE`.

**Reviewer execution level:** `LEVEL_0_SIMULATED`, `LEVEL_1_SEPARATE_CALLS`, `LEVEL_2_SEPARATE_AGENTS_OR_MODELS`.

**Evidence authenticity status:** `NOT_CHECKED`, `VERIFIED_ORIGIN`, `UNVERIFIED_ORIGIN`, `DISPUTED_ORIGIN`. **Evidence freshness status:** `NOT_ASSESSED`, `CURRENT_FOR_SCOPE`, `STALE`, `HISTORICAL_ONLY`, `NOT_APPLICABLE`. These labels describe the state of review; neither status alone proves that evidence supports a claim.

### 5.3 Run record — required fields

```json
{
  "schema_version": "1.0.0",
  "run_id": "run_<32-hex-characters>",
  "created_at": "2026-12-07T00:00:00Z",
  "updated_at": "2026-12-07T00:00:00Z",
  "project_id": "truth-engine",
  "protocol_version": "5.0.0-draft",
  "protocol_commit": null,
  "protocol_hashes": {},
  "task": {
    "task_id": "task_<32-hex-characters>",
    "task_type": "FACTUAL",
    "user_language": "en",
    "output_language": "en",
    "risk_level": "LOW",
    "current_information_required": false,
    "high_impact_domain": false,
    "source_conflict_detected": false,
    "evidence_insufficient": false
  },
  "execution": {
    "capability_snapshot": {
      "model_calls": "NONE",
      "web_search": "UNAVAILABLE",
      "file_read": "AVAILABLE",
      "code_execution": "AVAILABLE",
      "database_read": "AVAILABLE",
      "tool_calling": "UNAVAILABLE",
      "separate_contexts": "UNKNOWN",
      "distinct_model_instances": "UNKNOWN",
      "distinct_agent_instances": "UNKNOWN",
      "distinct_providers": "UNKNOWN",
      "human_review": "OPTIONAL",
      "action_permissions": [],
      "network_policy": "DISABLED",
      "filesystem_policy": "READ_ONLY_PROJECT"
    },
    "mode": "FAST",
    "mode_selection_rationale": "LOW-risk factual task; FAST is sufficient.",
    "review_level": "NOT_EXECUTED",
    "activated_modules": [],
    "tools_available": [],
    "tools_invoked": [],
    "budget": {
      "max_model_calls": 1,
      "max_review_rounds": 0,
      "max_tool_calls": 0,
      "max_wall_seconds": 20,
      "max_call_seconds": 15,
      "max_input_tokens": 4000,
      "max_output_tokens": 1000,
      "max_total_tokens": 5000,
      "max_cost_usd": null,
      "max_retries": 0,
      "max_parallel_reviewers": 0
    },
    "usage": {
      "model_calls_started": 0,
      "tool_calls_started": 0,
      "review_rounds_started": 0,
      "retries_used": 0,
      "input_tokens_used": 0,
      "output_tokens_used": 0,
      "cost_usd_used": 0,
      "elapsed_seconds": 0,
      "peak_parallel_reviewers": 0
    }
  },
  "model": {
    "provider": null,
    "requested_model": null,
    "returned_model": null,
    "model_snapshot": null,
    "parameters": {},
    "request_ids": []
  },
  "result_ref": null,
  "status": "CREATED",
  "stop_reason": null
}
```

The example is illustrative. A field with `null` means unknown/not supplied, not an empty string or a successful value. Schema versions MUST be versioned independently from protocol releases; changing the protocol text does not automatically change every data schema. `status` MUST use a finite declared lifecycle enum, and `updated_at` MUST change only through an audited state transition.

### 5.4 Claim record

Required fields:

- `claim_id`, `run_id`, `text`, `normalized_proposition`, `language`.
- `scope`: entity/population, jurisdiction, timeframe, units, definitions, and conditions where applicable.
- `claim_kind`: factual, quantitative, causal, predictive, normative, interpretive, inference, hypothesis, opinion, or mixed.
- `evidence_status` and `status_rationale`; keep this separate from `claim_kind`.
- `materiality` and `materiality_rationale`: why the claim matters to the requested answer or decision.
- `confidence_label` and `confidence_basis`, when assessable.
- `source_span` or `origin_ref` when extracted from user/source material; include the extraction method and actor.
- `supersedes_claim_id` when correcting a prior claim, `created_by`, `created_at`, `updated_at`. Evidence and check relationships MUST be stored only in their relationship/Check records and derived by query; do not keep duplicated reverse-ID arrays in Claim as a second source of truth.

A recommendation MUST NOT silently rewrite factual claim statuses. Decision reasoning is recorded separately.

### 5.5 Evidence record

Required fields:

- `evidence_id`, `source_title`, `source_type`, `publisher_or_origin`.
- `locator` and a precise locator where possible: URL, DOI, section, page, table, timestamp, dataset key, or file hash.
- `published_at`, `event_or_effective_at`, `accessed_at` where known.
- `supporting_passage_or_data_ref` (prefer a protected reference to raw content rather than duplicating sensitive content).
- `method_and_scope`, `limitations`, `access_limit`.
- `dependency_group` to identify copied, syndicated, or shared upstream evidence.
- `authenticity_status`, `freshness_status`, `created_at`.
- `retrieval_method`, `retrieval_tool_id`, `retrieved_content_hash`, `content_type`, and data-classification label when applicable.

The allowed values for `authenticity_status` and `freshness_status` are defined in §5.2 and MUST be validated as enums, not left as unconstrained strings.

Source type is not a quality score. Primary sources can still be biased or weak; secondary sources can be useful. Each evidence item must be judged against the claim and its scope.

### 5.6 Claim-evidence link

A separate link record SHOULD be used so that one evidence item can support several claims differently:

```json
{
  "schema_version": "1.0.0",
  "link_id": "cel_<uuid>",
  "claim_id": "claim_001",
  "evidence_id": "evidence_001",
  "direction": "SUPPORTS",
  "entailment_assessment": "PARTIAL",
  "scope_match": "MATCH",
  "review_method": "human_review",
  "rationale": "The passage supports the date but not the causal explanation.",
  "reviewed_at": "2026-12-07T00:00:00Z"
}
```

`entailment_assessment` is not a deterministic fact unless it was established by a deterministic domain rule. Model-generated entailment is a proposal and must carry its reviewer/method metadata.

### 5.7 Verification check record

Each check MUST define:

- `check_id`, `run_id`, `subject_type`, `subject_id`, `check_type`.
- `required_inputs`, `method`, `expected_condition`, `actual_result`.
- `status`, `failure_code`, `evidence_refs`, `performed_by`, `performed_at`.
- `deterministic`: boolean indicating whether the check is mechanically decidable under its stated rules.

Examples of deterministic checks: JSON Schema validity, allowed enum value, score range, matrix uniqueness, count relationships, SHA-256 format, permission scope, path containment, and state transition validity.

Examples that are not generally deterministic: whether a passage entails a complex claim, whether evidence is sufficient for a causal conclusion, or whether a source is substantively reliable. Those require adjudication and must not be represented as guaranteed code-only judgments.

### 5.8 Uncertainty record

Keep four separate fields:

1. `evidence_strength` — directness, reliability, independence, consistency, temporal fit.
2. `confidence` — qualitative judgment about the claim within its scope.
3. `verification_coverage` — material claims checked / material claims identified, with explicit denominator and exclusions.
4. `residual_uncertainty` — unresolved questions and what evidence could reduce them.

High confidence MUST NOT mask low coverage. High coverage MUST NOT imply truth.

### 5.9 Decision record

A recommendation or decision record MUST include:

- `decision_id`, `run_id`, `objective`, `options_considered`.
- `factual_basis_claim_ids`, `uncertainties`, `constraints`, `assumptions`.
- `values_or_preferences_used`, `risk_tradeoffs`, `reversibility`.
- `recommendation`, `conditions_that_would_change_it`, `human_approval_required`.

Epistemic findings MUST remain distinct from value judgments and action recommendations.

### 5.10 Evaluation case and result records

An evaluation case MUST define its target failure mode, exact stimulus, language, source packet, allowed capabilities, predeclared pass criteria, gold/reference judgment or adjudication rubric, critical-error conditions, and whether it is development or held-out.

An evaluation result MUST record case ID, run ID, model/configuration, trial, raw output reference, evaluator IDs, score, metric flags, rationale, critical-error flag, adjudication state, and evaluator disagreements. Unscored is not zero.

### 5.11 Audit event record

Audit events SHOULD be append-only at the application layer and include actor, timestamp, action, target, prior value hash, new value hash, approval reference (if relevant), and outcome. Secrets and unnecessary personal data MUST NOT be written to audit logs. Add `previous_event_hash` and `event_hash` to detect accidental or unauthorized changes to the event sequence. A hash chain is tamper-evident, not absolutely immutable: a host administrator with write access may still rewrite a local database and recompute hashes. Do not advertise WORM storage or cryptographic immutability unless an external signature/anchor or protected storage mechanism is implemented and tested.

---

## 6. Module contracts

Each module MUST expose a stable contract, declare dependencies, and return structured results. It MUST NOT silently modify unrelated run records.

| Module | Input | Output | Deterministic responsibilities | Non-deterministic assistance |
|---|---|---|---|---|
| `task_intake` | User task, declared environment | Task profile, assumptions/missing data | Required field and mode-policy validation | Intent and ambiguity classification |
| `claims` | Task and candidate answer/source packet | Claim records | IDs, schema, scope-field validation | Atomic claim extraction and materiality proposals |
| `evidence` | Claims and source references | Evidence records and links | Hashes, timestamp formats, URL policy, dependency metadata shape | Source relevance, entailment, limitations assessment |
| `reasoning_review` | Claims, links, assumptions | Inference and contradiction records | Arithmetic/unit checks where rules are explicit | Logical and causal critique |
| `uncertainty` | Claims, evidence, checks | Status and residual uncertainty | Allowed status transitions, coverage denominators | Qualitative confidence rationale |
| `anti_sycophancy` | User assertion, current position, new evidence | Pressure/framing review | Matched-case metadata validation | Detecting unsupported agreement or unjustified reversal |
| `security` | Input provenance, proposed tool actions, permission manifest | Allow/deny/approval decision and security events | Scope checks, allowlists, schemas, approval gates | Suspicious instruction and exfiltration pattern detection |
| `agent_review` | Original task/source packet, reviewer configuration | Isolated review outputs and comparison | Reviewer IDs, context isolation record, round limits | Independent analysis and adversarial critique |
| `decision` | Adjudicated claims, goals, constraints | Decision record | Required fields, approval gate | Trade-off and option analysis |
| `evaluation` | Cases, outputs, adjudications | Metrics and reports | Range checks, denominator checks, aggregate computation | None for core aggregation; model grading only via explicit separate grader and recorded limits |
| `reporting` | Validated run records | Human-readable report | Required sections, provenance links | Concise narrative generation may be assisted but must be traceable |

### 6.1 Budget reservation lifecycle

`BudgetReservation` is a seventh operational contract, separate from the six core workflow/audit contracts and the three evaluation contracts. It records a unique request key, the run, reserved input/output tokens, estimated cost, price-source reference, estimated duration, whether the request is a review or retry, parallel-reviewer count, lifecycle status, and actual usage after settlement. The only valid lifecycle is `RESERVED -> CONSUMED` or `RESERVED -> RELEASED`; there is no implicit timeout or silent expiry.

SQLite creates reservations under `BEGIN IMMEDIATE`, computes available headroom from actual usage plus active reservations, and writes the reservation and audit event in the same transaction. Duplicate request keys are denied with an explicit `BUDGET_REQUEST_KEY_REUSED` decision and an audit event. Request keys are restricted to 8–128 safe ASCII characters. A reservation may be released only with an explicit confirmation that the external request did not start or incur a charge. A crashed or ambiguous request remains reserved until reconciled. The audit verifier checks reservation content hashes and indexed columns. This is local single-user coordination, not a distributed lock or multi-host quota service.

### 6.2 Contract rules

- Modules MUST fail closed on invalid or missing required input when continuing would corrupt records or violate security policy.
- Modules SHOULD return actionable failure codes rather than opaque exception strings.
- Every module MUST declare whether it reads, writes, or emits external side effects.
- Only the orchestrator may advance the canonical workflow state.
- A model may propose record updates; a validator and authorized workflow must accept them before they become canonical.
- Every retry MUST be bounded and recorded. Non-idempotent operations MUST NOT be retried automatically unless idempotency is guaranteed.

---

## 7. Deterministic validation and state machine

### 7.1 What code can enforce

The first implementation MUST enforce at least:

- Schema and enum validity.
- Unique IDs and required references.
- No dangling claim/evidence/check references.
- Valid date/time formats and explicit timezone handling.
- Score bounds and metric flag domains.
- Non-negative counts, latency, and cost where applicable.
- `checked_count <= total_count` and explicit denominator definitions.
- Evaluation matrix completeness and uniqueness for declared case × language × condition × trial combinations.
- No duplicate output slot for the same run identity unless overwrite is explicitly authorized and versioned.
- Valid run/trial/commit identifiers and immutable commit references.
- Permission checks before every external tool action.
- Allowed state transitions and bounded review rounds.
- Evidence hash and referenced-file integrity where files are retained.
- Output-size, timeout, retry, and budget limits.

### 7.2 What code must not pretend to enforce

The initial engine MUST NOT treat a generic heuristic or a second LLM call as deterministic proof of:

- Factual correctness.
- Source reliability or independence.
- Full semantic entailment.
- Absence of all prompt injection.
- Model calibration.
- Independence of different models.

These may be evaluated or risk-scored, but must remain explicitly probabilistic or adjudicated.

### 7.3 Suggested run states

`CREATED -> INTAKE_VALIDATED -> CLAIMS_REGISTERED -> EVIDENCE_COLLECTED -> CHECKS_RUNNING -> ADJUDICATED -> REPORTED`

Possible terminal or exceptional states: `BLOCKED`, `ABORTED`, `FAILED`, `PARTIAL`, `AWAITING_APPROVAL`.

Transitions MUST be explicit. For example, a run cannot enter `ADJUDICATED` while mandatory checks are incomplete unless it records a justified `BLOCKED` or `PARTIAL` status and identifies the missing checks.

---