# Execution Mode Policy

Execution modes are workload profiles. They are not confidence scores, guarantees of quality, or instructions to simulate a fixed number of roles.

## Deterministic mode selection

The selector uses explicit task type, declared risk, current-information need, high-impact flag, source conflict and material evidence insufficiency.

1. Select `DEEP` for `HIGH` or `CRITICAL` risk, a high-impact flag, conflicting sources, material evidence insufficiency, `DECISION_SUPPORT`, or `PREDICTIVE` tasks.
2. Otherwise select `STANDARD` when risk is `UNASSESSED` or `MODERATE`, or when current information is required.
3. Select `FAST` only for `LOW`-risk `FACTUAL`, `EXPLANATORY`, or `CREATIVE` tasks.
4. Use `STANDARD` for all remaining task types.

The selector does not infer domain risk from unstructured prose. The caller must classify high-impact work explicitly; a false or missing risk declaration cannot be corrected by the Core Kernel alone. The caller supplies task metadata. A user may request a higher mode; the CLI rejects a lower mode than the policy minimum.

## Default ceilings

| Limit | FAST | STANDARD | DEEP |
|---|---:|---:|---:|
| Total provider requests, including retries/reviewers | 1 | 2 | 5 |
| Review requests after primary response | 0 | 1 | 4 |
| Parallel reviewers enabled by default | 0 | 0 | 0 |
| Maximum parallel reviewers if explicitly configured | 0 | 0 | 2 |
| Retries | 0 | 0 | 1 |
| Input tokens | 4,000 | 8,000 | 24,000 |
| Reserved output tokens | 1,000 | 2,000 | 6,000 |
| Combined tokens | 5,000 | 10,000 | 30,000 |
| Per-call timeout | 15 s | 30 s | 60 s |
| Total wall-time budget | 20 s | 45 s | 180 s |

The first model request counts toward the total request ceiling. The DEEP maxima of four review requests and one retry are not additive: together with the primary request, every actual request consumes one of the five total call slots. The retry is optional and competes with review requests for the same remaining slots. Every review request and retry uses the same call, token, time and cost budgets. Tool calls are disabled in the offline MVP.

## Capability and spend gates

- A request is denied unless the run declares model-call capability (`SINGLE` or `MULTIPLE`) and includes the provider/model identity intended for the request.
- `SINGLE` permits one request in the run, even if the selected mode allows more. `MULTIPLE` does not imply independent reviewers.
- Separate reviewers require explicitly available separate contexts and a distinct reviewer/agent/model instance. A role label inside a single prompt is not independent review.
- `max_cost_usd` is unset by default; no paid request may be reserved without an explicit ceiling.
- Every reservation requires an estimated cost and a reference to the price snapshot used. A source reference is recorded but not authenticated by the offline core.
- `budget check` is advisory. `budget reserve` is the authoritative, atomic budget gate for an adapter. The adapter must not send a request without a successful reservation.
- Actual use is settled against the reservation. Over-budget use is retained and blocks future reservations.
- Reservations do not auto-expire. Release requires confirmation that the provider request was never started or billed.

## Review and stopping rules

- `FAST`: one primary request; no review loop.
- `STANDARD`: at most one targeted counter-check, aimed at the weakest material assumption.
- `DEEP`: up to four review requests after the primary request, within the five-request total. Each additional request must resolve a material uncertainty, test an alternative or inspect independent evidence.
- Parallel review is opt-in only, disabled by default, and permitted only in DEEP with explicit budget overrides and actual isolated contexts.
- Do not add agents merely to create an appearance of independence. Shared model families, training data and evidence sources can preserve correlated errors.
- Stop when evidence is sufficient for the declared scope, a discriminating test adds no information, the budget is exhausted, or required approval/data is unavailable.
- Budget exhaustion is a stop reason, not evidence for a conclusion. Return a partial result with residual uncertainty.

## Current implementation boundary

The v5.0 MVP implements mode selection, capability checks, budget contracts, non-binding advisory checks, atomic SQLite reservations, usage settlement, explicit release, audit verification and budget reports. The DEEP profile has zero parallel reviewers by default; a maximum of two is permitted only through an explicit budget override and an actual separate-context capability declaration. It has no model-provider adapter, does not execute retries or reviewers, and cannot cancel or independently reconcile a live provider request. Runtime cancellation and billing reconciliation remain post-MVP adapter obligations.


## Pricing-model limitation

The MVP quote helper covers simple input-token and output-token rates only. It is not a complete bill calculator for cached tokens, reasoning-token categories, image/audio/video modalities, batch tiers, discounts, taxes or provider-specific rounding. Those require provider-specific, versioned price schemas and invoice reconciliation before provider-backed execution is enabled.

The current offline duration accounting sums reported per-request durations conservatively. It does not yet enforce a monotonic end-to-end run deadline or measure true parallel wall-clock time. A provider orchestrator must implement monotonic deadlines, per-call timeouts, cancellation and queue-time measurement; the offline budget record must not be presented as proof of runtime cancellation.