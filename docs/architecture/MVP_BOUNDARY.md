# MVP Boundary and Deferred Architecture

## Included now

The first release is a local, single-user, offline-capable Python package. It contains validated Pydantic records, deterministic validators, SQLite persistence, a command-line interface, a 25-case English pilot inventory and 75-slot comparison plan, and automated tests.

The MVP stores and checks evidence records. It does not independently discover evidence or decide factual truth. Semantic entailment remains an explicitly attributed human/model/external-review assessment; the MVP does not pretend that a deterministic string or schema check can establish it.

## Deferred

1. Provider adapters and model calls.
2. Network retrieval and source fetchers.
3. Separate model calls and independent-agent orchestration.
4. Skill distribution.
5. MCP server; the first version should expose read-only operations by default.
6. HTTP API, plugin, and graphical interface.
7. Multi-user deployments, cloud storage, distributed audit, encrypted database layer, and external actions.

## Operational policy included in MVP

Execution mode is selected from explicit task metadata, not model intuition. FAST allows one model call and no review rounds; STANDARD allows two model calls and one targeted review round; DEEP allows up to five calls and five rounds. Token, per-call timeout, total wall-time, retry, and parallel-reviewer ceilings are recorded and validated.

Paid model-call preflight requires an explicit `max_cost_usd` ceiling and a provider/model price-snapshot reference. The budget gate checks call count, token reservations, expected latency, price quote, retry and reviewer limits. Usage recorded after an external run is audited, including overruns. The MVP does not contain a provider adapter, so it cannot execute, cancel, or independently reconcile real requests; those controls must be wired to the gate before a provider adapter is released.

The core prompt is maintained separately in `prompts/TRUTH_ENGINE_V5_KERNEL_EN.md`. It defines one targeted counter-check rather than requiring fictional Analyst/Critic/Auditor role-play. Specialized security, source-review and domain modules remain on-demand policy documents until a real loader/orchestrator is implemented.

## Extension rules

All future interfaces must call the same Core contracts and policy methods. They must not duplicate claim adjudication or bypass validation. New network-facing capabilities require a separate threat model, allowlist/credential policy, resource limits, security tests, and documented consent/authorization behavior.


Atomic reservations use SQLite `BEGIN IMMEDIATE` and are valid only for one local database. They do not provide distributed locking, provider-side idempotency, price-feed authentication, cancellation of an in-flight request, or billing reconciliation.