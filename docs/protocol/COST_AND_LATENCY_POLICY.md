# Cost and Latency Control Policy

## Objective

Keep verification proportionate to risk without repeated full-context calls, unbounded review loops, or unplanned spend. Cost and latency limits must be enforceable by the orchestration layer, not merely requested in a prompt. Efficiency never justifies skipping a check needed to support a material conclusion.

## Budget model

Each run has explicit ceilings for model calls, review calls, retries, tools, input tokens, reserved output tokens, combined tokens, per-call time, total wall time, parallel reviewers, and USD cost. A missing `max_cost_usd` disables provider-call reservation. A provider-declared free call still requires an explicit zero-cost cap and a price-source reference.

The default profiles are:

| Limit | FAST | STANDARD | DEEP |
|---|---:|---:|---:|
| Total provider requests, including retries/reviewers | 1 | 2 | 5 |
| Review requests after the primary request | 0 | 1 | 4 |
| Parallel reviewers enabled by default | 0 | 0 | 0 |
| Maximum parallel reviewers if explicitly configured | 0 | 0 | 2 |
| Retries | 0 | 0 | 1 |
| Input tokens per run | 4,000 | 8,000 | 24,000 |
| Reserved output tokens per run | 1,000 | 2,000 | 6,000 |
| Combined tokens per run | 5,000 | 10,000 | 30,000 |
| Per-call timeout | 15 s | 30 s | 60 s |
| Total wall-time budget | 20 s | 45 s | 180 s |

The primary request counts toward the total call limit. The DEEP maxima of four review requests and one retry are not additive: together with the primary request, every actual request consumes one of the five total call slots. The retry is optional and competes with review requests for the same remaining slots. A retry, targeted counter-check, or independent reviewer request consumes the same call, token, time, and cost budgets. DEEP permits additional review only when the check can test a material alternative, resolve conflicting evidence, or assess a consequential uncertainty. Parallelism is not automatically enabled by selecting DEEP.

## Request lifecycle

A provider adapter MUST use this sequence:

1. **Plan:** choose the minimum mode from explicit task metadata and build the exact request configuration.
2. **Quote:** estimate input tokens and reserve the maximum output-token allowance. Obtain provider/model rates from a current, attributable price snapshot. The core does not maintain a universal price table.
3. **Check:** the non-binding `budget check` command can explain whether a proposed request appears to fit. It does not reserve resources and MUST NOT be treated as permission to send a request.
4. **Reserve:** create an atomic `budget reserve` record before sending the request. Reservation checks include observed usage plus all active reservations. SQLite serializes the transaction so concurrent local callers cannot each consume the same remaining budget.
5. **Execute:** send exactly the request represented by the reservation. Use the same request key as the provider's idempotency key where the provider supports one.
6. **Settle:** record actual provider-reported input/output tokens, billed or reported cost, elapsed time, and request identity against the reservation. The reservation becomes `CONSUMED`; actual overruns are retained and further reservations are blocked.
7. **Release:** release a reservation only after confirming that the provider request was never submitted or incurred no charge. The operator confirmation is an auditable assertion, not cryptographic proof.

A request key is unique within its run. Reusing a key is rejected; use a new key for a genuinely new request or retry. Each retry requires a new reservation and consumes the retry and model-call budgets.

Reservations do not expire automatically. If the process crashes while a request may still be in flight, the reservation remains active and fails closed until its outcome is reconciled. Do not release it simply because time has passed. This avoids freeing budget while a provider may still bill the request.

## Cost controls

- `max_cost_usd` is a per-run hard ceiling. It is unset by default; an unset ceiling authorizes no reservation.
- A reservation requires an estimated cost and a non-empty reference to the provider/model price snapshot.
- Price-source references are provenance labels supplied by the adapter. The MVP validates their presence but cannot authenticate their accuracy or freshness.
- The estimate MUST include the reserved maximum output tokens, not only expected completion length.
- Active reservations count against call, review, retry, token, time and cost headroom.
- If actual use exceeds the estimate or run ceiling, record the real usage anyway, flag the overrun, and deny subsequent reservations.
- The MVP counts the sum of per-request duration estimates/observations conservatively against its time budget. A future orchestrator must also measure request-to-response wall-clock time and the end-to-end run deadline separately, especially when real concurrency is introduced. A provider may bill differently from its public quote. The engine cannot prevent an overrun from an already submitted request; it can stop new requests after the overrun is recorded.

## Latency controls

- Apply both a per-call timeout and a run deadline. The run deadline includes queueing, request execution, retries and review calls.
- STANDARD is sequential by default and uses at most one targeted counter-check.
- Parallel reviewers are disabled by default in every mode. They may be explicitly enabled in DEEP only, with separate contexts, distinct reviewer instances, a declared capability snapshot and sufficient budget. They reduce wall time only when genuine concurrency exists, but duplicate context and token costs.
- Retry only transient transport/provider failures. Never retry merely because a reviewer disagrees. A retry consumes another call and cost reservation.
- Stop duplicate checks that add no evidence or discriminating test.
- On timeout or budget exhaustion, stop further requests and return the best supported partial result with a recorded stop reason.

## Measurement and reporting

Record per run and, where available, per request:

- provider, model ID and immutable model snapshot;
- prompt/input and completion/output token counts;
- requested output-token limit;
- model-call, retry, review-call and tool-call counts;
- quoted estimate, actual cost and price-source reference;
- reservation ID, request ID, and settlement state;
- per-call latency and total wall time;
- median and p95 latency for comparable runs;
- quality outcomes, critical errors, false agreement, contrarian errors and abstention rates.

Report quality beside cost and latency. A cheaper or faster run is not an improvement if it omits needed verification or increases critical errors. Small or unmatched samples do not support universal efficiency claims.

## Offline MVP boundary

The MVP implements deterministic mode selection, budget validation, non-binding preflight, atomic local reservations, settlement/release accounting, audit events and budget reports. It does not send model requests, obtain provider prices, cancel in-flight requests or independently reconcile invoices. Those require a provider adapter and provider-specific contract/security tests. A caller can still lie about estimates or provider-reported use; the MVP makes those values traceable but cannot independently verify them. A local administrator who can replace the database and recompute the audit chain can still rewrite local history; reservations are not a distributed quota service or remote billing guarantee.


## Pricing-model limitation

The MVP quote helper covers simple input-token and output-token rates only. It is not a complete bill calculator for cached tokens, reasoning-token categories, image/audio/video modalities, batch tiers, discounts, taxes or provider-specific rounding. Those require provider-specific, versioned price schemas and invoice reconciliation before provider-backed execution is enabled.

The current offline duration accounting sums reported per-request durations conservatively. It does not yet enforce a monotonic end-to-end run deadline or measure true parallel wall-clock time. A provider orchestrator must implement monotonic deadlines, per-call timeouts, cancellation and queue-time measurement; the offline budget record must not be presented as proof of runtime cancellation.