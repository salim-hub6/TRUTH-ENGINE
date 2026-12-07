# TRUTH ENGINE v5.0 — Engineering Critique and Closure Register

**Review target:** v5.0 MVP implementation candidate, specification v0.8, current test report and traceability register.  
**Review date:** 2026-12-07  
**Review type:** Static design review plus local test, packaging, CLI and adversarial storage checks.

## Executive verdict

The v5.0 direction is materially stronger than the original text-only protocol: it separates the epistemic method from deterministic validation, records claim/evidence relationships, constrains state transitions, provides an offline CLI and SQLite store, and adds an atomic local budget lifecycle. The seven v4.0 layers are retained as a conceptual workflow rather than seven mandatory model calls.

The MVP is a locally tested implementation candidate, not a stable or efficacy-validated release. There is no model provider, network retrieval, independent-agent orchestration, MCP server, Skill package, HTTP API, Plugin, or UI. Local tests demonstrate software mechanics only; they do not demonstrate that a model becomes more truthful.

## Closed in the current implementation

| Finding | Disposition | Evidence |
|---|---|---|
| Held-out prompts appeared inside a public proposed tree | Closed in design | No private prompts or answer keys are included in the public v5.0 tree; only public draft fixtures are included |
| MVP contract/evaluation scope was ambiguous | Closed for MVP | Six core workflow/audit contracts, a reservation lifecycle contract, and three evaluation contracts are distinguished |
| CLI lifecycle was incomplete in the early draft | Closed for current command surface | Init, create, import, inspect, transition, export, matrix validation, summary, budget and audit commands are tested |
| Mixed enum casing in examples | Closed in current schemas/tests | Canonical enums are strict and tested |
| Capability snapshot was incomplete in prose | Partially closed | Inline snapshot records capability availability and execution constraints; external manifests are deferred |
| Duplicate confidence sources | Closed in current data model | Confidence and uncertainty are not accepted as two ungoverned authoritative values |
| Claim/evidence relation was ambiguous | Closed | `ClaimEvidenceLink` is the canonical relation |
| Review loops could expand without cost controls | Closed for offline budget mechanics | Mode ceilings, review-round ceilings, atomic request reservations and settlement are tested |
| Duplicate request could be reserved twice | Closed locally | Request key uniqueness and denial are audited within a run |
| Reservation could be released after an ambiguous crash | Closed by fail-closed policy | No auto-expiry; release requires explicit not-started confirmation |
| Record content could be changed without audit detection | Improved | Current record hashes are checked against audit integrity references; a local administrator can still rewrite the DB and recompute hashes |
| Package version disagreed with installed CLI output | Closed | Isolated wheel prints package metadata version 0.2.0 |
| Arabic files were mixed into the new v5 branch | Closed for target branch | v5.0 workspace and target path inventory contain English-only files; v4.1 historical branch is unchanged |

## Remaining high-priority limitations

### HIGH-01 — Cost estimate is not a provider bill

The current estimator uses input and output token rates. It does not yet model cached tokens, reasoning-token classes, image/audio/video modalities, batch pricing, tiered rates, taxes or provider-specific billing adjustments. A future provider adapter must implement versioned provider pricing schemas and preserve raw usage/billing metadata.

### HIGH-02 — Time budget is not real end-to-end latency enforcement

The MVP adds reported per-call durations conservatively. It does not start a monotonic end-to-end timer, include actual queueing, cancel requests at deadline, or measure real parallel wall time. Do not describe the current budget field as a tested runtime cancellation mechanism.

### HIGH-03 — Local quota is not distributed quota

`BEGIN IMMEDIATE` serializes reservation decisions for callers sharing one SQLite database. It does not coordinate multiple hosts, copied databases, or remote workers. Multi-host execution needs a central transactional quota store and multi-process/multi-host race tests.

### HIGH-04 — Ambiguous reservations require reconciliation

Reservations intentionally do not expire. If a process fails after a provider request may have been sent, the reservation remains active. A provider adapter needs status lookup, idempotency and billing reconciliation before it can safely release or settle an ambiguous reservation.

### HIGH-05 — Pricing provenance is not authenticated

The pricing-source reference is supplied by the caller. Presence is validated, but origin, freshness and rate integrity are not. A later provider integration must verify signed or otherwise trusted price snapshots.

### HIGH-06 — Evaluation remains unrun

There are 25 public English draft stimuli and 75 planned comparison slots. There are zero model outputs, adjudicated scores or tested model-version records. No efficacy claim is supported.

### HIGH-07 — Data protection features remain limited

SQLite is local and single-user, but encryption, backup/restore automation, remote audit anchoring, authenticated reviewer identities and a private hold-out store are not implemented. Sensitive raw source content should not be stored by default.

### HIGH-08 — Code license remains unresolved

The root license applies to the original written protocol/documentation and does not explicitly license the new Python package. The repository must not describe the package as open-source until the owner selects and applies a code license.

### HIGH-09 — CI and repository gates remain pending

Local tests and wheel checks do not replace GitHub Actions. The exact pushed commit must pass the pull-request workflow, and the full PR diff must be reviewed before merge. Branch protection is not assumed to be enabled.

## Cost and latency design review

The current default is deliberately conservative:

| Mode | Total model calls | Review requests after primary | Retries | Parallel reviewers by default |
|---|---:|---:|---:|---:|
| FAST | 1 | 0 | 0 | 0 |
| STANDARD | 2 | 1 | 0 | 0 |
| DEEP | 5 | Up to 4 | Up to 1 | 0 |

All review requests and retries share the same total call/token/time/cost ceilings. Therefore DEEP's four review requests and one retry are not additive to the five-call cap; the primary request consumes one of those five calls. Parallel review is disabled in all default profiles. An explicit DEEP override may permit at most two parallel reviewer instances only when genuinely separate contexts and sufficient budget are declared; the MVP does not implement the parallel orchestrator.

Mode selection is deterministic from explicit task metadata, not free-form prose inference. A missing or incorrect risk declaration remains a caller/deployment limitation. STANDARD uses one targeted counter-check rather than seven layer-by-layer calls. Specialist modules are loaded only when material to the task. Budget exhaustion is a stop reason, not evidence for a conclusion.

## Final disposition

The local MVP may proceed to GitHub CI and pull-request review. Merge must wait for the exact PR head to pass CI, a clean diff review, English-only path validation, and a check that documentation matches the code. The remaining post-MVP gaps above must stay visible in release notes and must not be marketed as solved.