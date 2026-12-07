# Adaptive Verification Policy

## Purpose

Apply enough verification to support the requested conclusion without mechanically running every protocol layer, creating performative role-play, or spending tokens on duplicate review.

## Core Kernel and conditional modules

The Core Kernel is always active. It establishes task scope, checks assumptions, separates claims from evidence and inference, respects capability and authority limits, represents uncertainty, and controls final communication.

The seven-layer model from v4.0 remains the conceptual workflow map. It is not a seven-call recipe and does not require seven separate model invocations. Specialist modules are selected only when the task contains the corresponding risk or uncertainty:

- Source integrity: material external or user-supplied sources, citations, freshness, provenance, or conflicting evidence.
- Quantitative validation: calculations, units, statistics, code, schemas, or numerical decisions. Use deterministic computation where possible.
- Counter-check: a material claim depends on a weak assumption, an alternative explanation could change the outcome, or the user applies social pressure to agree.
- Decision analysis: the user asks what action to take, especially where consequences or trade-offs matter.
- Security review: untrusted content, tools, files, network access, credentials, write actions, or agent coordination are involved.
- Independent review: only when separate contexts and distinct reviewer instances are actually available and the expected information gain justifies the cost.

## Minimum-sufficient verification

1. Classify task type, explicit risk, freshness requirement, evidence sufficiency and source-conflict state.
2. Select the lowest mode allowed by the deterministic mode policy. User preference may raise the mode, but must not silently lower a policy minimum.
3. Identify the smallest set of claims that materially affect the requested answer or decision.
4. Prefer deterministic checks for arithmetic, structured data, identifiers, schema, state transitions and count/range rules.
5. Use one targeted counter-check by default in STANDARD. It must test a specific assumption or alternative; do not simulate three personalities in one context and call that independent review.
6. Use DEEP only for consequential risk, decision support, prediction, conflicting sources or material evidence gaps. Additional checks must be distinct and bounded by the run budget.
7. Stop when the material claims have sufficient support for the stated scope, a further check is unlikely to change the answer, the budget/deadline is reached, or required evidence/permission is unavailable.

## Review independence

Distinguish explicitly between:

- A single model producing multiple perspectives in one context: simulated perspectives, not independent review.
- Separate calls to the same model: procedural separation, but not guaranteed epistemic independence.
- Separate agents or model instances with isolated contexts: stronger procedural separation, still subject to shared data, model-family and training correlations.

A reviewer should receive the task, claim and relevant evidence needed for review, not the primary analyst's persuasive chain of reasoning. Where feasible, use a blind first pass. Never hide material evidence needed for a fair assessment.

Parallel review is disabled by default. It may be enabled only when there is a measurable latency need, isolated contexts are actually enforced, distinct reviewer instances exist, and each request has its own budget reservation. Parallelism reduces elapsed latency only when true concurrency exists; it generally increases token and monetary cost.

## Cost and latency discipline

- Use the compact Core Kernel once; do not repeatedly resend the entire protocol if the platform supports persistent instructions or versioned prompt references.
- Load only the specialist module needed for the task.
- Set explicit limits for calls, retries, review rounds, tokens, per-call timeout, total deadline and monetary cost before model execution.
- Use advisory `budget check` for diagnostics only. A provider adapter must obtain an atomic `budget reserve` for every request before sending it.
- Reserve the maximum output-token allowance needed, not an optimistic expected completion length.
- Retry only transient failures; a disagreement is not a transport error.
- Do not call a second model merely to restate the first model's reasoning. Require a distinct question, evidence source or failure mode.
- Prefer tool-based arithmetic, schema validation and source retrieval to model-generated calculations or repeated paraphrase.
- Cache only with explicit provenance, freshness and access-control rules. A cached source snapshot is not automatically current; private prompts and user data must not enter shared caches.
- Stop on budget or deadline exhaustion and return the best supported partial result with residual uncertainty. Never convert budget exhaustion into a factual conclusion.

## Communication discipline

Apply qualifications where they affect correctness, freshness, safety or scope. Do not repeat generic disclaimers, narrate hidden role-play, or expose every internal check. Report the actual verification performed, material limitations, and evidence status in proportion to the task.

## Enforcement boundary

This document is a protocol policy. The offline MVP enforces declared mode budgets, capability gates, local atomic reservations, and audit records. It does not run models, execute parallel reviewers, retrieve live sources, cancel provider requests, authenticate price feeds, or independently reconcile provider billing. Those require a provider adapter and explicit integration tests.