# TRUTH ENGINE v5.0
## Architecture & Implementation Specification — Part 1 of 5

**Document status:** Draft v0.8 — modularized specification; includes budget reservation, adaptive verification, cost/latency controls and current local validation evidence; implementation candidate, not a stable release  
**Project:** TRUTH ENGINE  
**Repository:** https://github.com/salim-hub6/TRUTH-ENGINE  
**Prepared against:** `main` (v4.0) and `development/v4.1-modular-preview`  
**Review snapshot:** 2026-12-07  
**Baseline commits:** `main` = `13a4710f32299b2ff3f73677cb73ac318ca3deee`; `development/v4.1-modular-preview` = `8c1a735a40aa1271d046c8baaac55dfe7926498c`  
**Normative language:** “MUST”, “MUST NOT”, “SHOULD”, “SHOULD NOT”, and “MAY” express requirement strength.  
**Change-control rule:** This specification describes the current v5.0 MVP implementation candidate. Changes to `main` remain gated by the implementation pull request, CI results, diff review, and migration checks. The MVP is not a stable release.

---

## 0. Executive decision

TRUTH ENGINE v5.0 SHOULD become a **provider-neutral, independently executable verification framework** with multiple delivery interfaces. It MUST NOT be implemented as only a Skill, only an MCP server, or only a larger prompt.

The recommended long-term product shape is:

1. **Python Core Engine:** shared data models, workflow contracts, deterministic validation, policy enforcement, audit records, storage interfaces, and evaluation logic.
2. **Prompt/Skill Adapter:** concise behavioral instructions that tell an AI agent when and how to use the engine. It is an interface, not the authority for security or correctness.
3. **MCP Adapter:** exposes explicitly authorized engine functions as tools and, where useful, read-only resources and prompt templates.
4. **CLI:** allows local, scriptable operation without requiring a chat platform. Some commands (schema validation, data validation, evaluation summaries) MUST work without an LLM or API key.
5. **Optional API and platform integrations:** added only after the Core and contracts are stable.

The protocol remains the normative epistemic method. The software enforces only the rules that can actually be checked by software. It MUST NOT claim that deterministic validation proves factual truth, that a prompt guarantees model behavior, or that multiple calls automatically create independent agents.

### 0.2 First implementation boundary — deliberately small MVP

The first implementation remains deliberately local and provider-free. The current MVP workspace now implements the following scope:

1. **Six core workflow/audit contracts:** `Run`, `Claim`, `Evidence`, `ClaimEvidenceLink`, `Check`, and `AuditEvent`.
2. **One budget lifecycle contract:** `BudgetReservation`, plus nested `ObservedModelCallUsage`. Reservations bind an estimated request to one run before execution and are settled or explicitly released afterward.
3. **Three evaluation contracts:** `EvaluationCase`, `EvaluationMatrix`, and `EvaluationResult`. They are required to validate the public pilot inventory and structured evaluation metadata; they do not imply that model outputs have been collected or scored.
4. **Deterministic validators:** schema, identifiers, references, enumerations, timestamps, state transitions, score/flag domains, finite numeric values, JSON/JSONL strictness, and matrix/count relationships.
5. **Local SQLite persistence:** single-user storage, schema versioning through `1.3.0`, migrations from development schemas `1.0.0`, `1.1.0`, and `1.2.0`, transaction-controlled imports, atomic budget reservations, audit records, and JSONL import/export.
6. **Offline CLI:** database initialization, record validation/import/list/show/export, run creation/transitions, evidence-link review, claim adjudication, matrix validation, evaluation summaries, schema export, and audit verification. These paths do not call a model provider or network service.
7. **Public pilot inventory:** 25 fixed English-language stimuli with expected behaviors and critical-failure criteria, plus 75 planned comparison slots across `BASE_MODEL`, `V4_0`, and `V5_0_KERNEL`. The cases remain `DRAFT` review-status fixtures, not a validated gold benchmark. The matrix and result template contain no model outputs or scores.
8. **Budget control:** capability-gated requests, mode-specific ceilings, advisory preflight, atomic reservation, settlement/release, actual-use overrun handling, and audit verification. Parallel reviewers are disabled by default and require explicit configuration.
9. **Tests and packaging:** unit/contract/CLI/storage/budget tests, an end-to-end offline workflow test, a Python package build, and an isolated wheel-install smoke test.

The MVP deliberately does **not** include provider/API execution, internet research tools, actual multi-agent orchestration, MCP, Skill packaging, HTTP API, Plugin, web UI, domain-specific high-impact modules, encrypted database storage, or write-capable external actions. The original v4.0 English protocol remains available as historical reference. The v4.1 development branch remains unchanged as a separate legacy source; its bilingual pilot, scripts, and matrix are not copied into the English-only v5.0 branch.

The MVP is complete as an offline software candidate only to the extent demonstrated by the tests and commands recorded in `docs/engineering/TEST_AND_QUALITY_REPORT.md`. Model-level effectiveness evaluation is still pending. No reduction in hallucination or sycophancy is claimed.

### 0.1 Main architectural principle

**Separate epistemic method, deterministic enforcement, probabilistic model assistance, and external interfaces.**

- Method defines how claims, evidence, uncertainty, criticism, and decisions are handled.
- Deterministic code validates schemas, state transitions, counts, ranges, permissions, provenance fields, hashes, and other mechanically decidable conditions.
- Models may assist with claim extraction, source interpretation, counter-hypotheses, and semantic assessment, but their outputs remain proposals until checked according to the workflow.
- Adapters connect the engine to providers and platforms without duplicating the core rules.

---

## 1. Goals, non-goals, and success conditions

### 1.1 Goals

V5.0 MUST:

- Preserve the useful epistemic principles of v4.0 and the operational specifications introduced in v4.1.
- Work without depending on a single model provider, prompt hierarchy, or agent framework.
- Offer a usable local executable interface and reusable Python package.
- Represent material claims, evidence, sources, checks, uncertainty, decisions, and evaluation runs as structured records.
- Enforce deterministic requirements in code where feasible.
- Keep untrusted source material and model/agent messages separate from trusted control instructions.
- Use least privilege and explicit action boundaries for tools and integrations.
- Support single-model, separate-call, and multi-agent execution while recording which actually occurred.
- Keep the core records language-labelled and provider-neutral. The current v5.0 branch, documentation, and pilot fixtures are English-only by owner direction; Arabic runtime behavior is not claimed or evaluated in this MVP.
- Measure accuracy-related outcomes, false agreement, excessive abstention, security failures, latency, tokens, and attributable costs.
- Make all material results reproducible to the extent allowed by provider and data access.

### 1.2 Non-goals

V5.0 MUST NOT claim to:

- Eliminate hallucinations or guarantee correctness.
- Prove a claim true merely because its schema or workflow validation passed.
- Create tools, memory, permissions, web access, or independent agents that the deployment does not provide.
- Make every provider behave identically.
- Treat model-reported confidence as statistically calibrated probability.
- Treat consensus, majority vote, role labels, or repeated assertions as evidence.
- Automatically perform high-impact or irreversible actions without the relevant authorization and approval mechanisms.
- Replace expert or human review where the use case requires it.

### 1.3 Success conditions for a v5.0 release candidate

A release candidate is not ready until:

1. Core data contracts are versioned and validated.
2. Deterministic validators have positive and negative tests.
3. The CLI can validate records and run an evaluation summary without an LLM connection.
4. Provider and MCP adapters pass contract and security tests.
5. The v4.1 pilot data and runner are migrated or explicitly retained as legacy, with no silent loss of cases or run records.
6. The v5.0 English-only branch contains no Arabic-language documentation or translated fixtures. Any future multilingual release must define and pass its own language-specific evaluation gates.
7. A held-out evaluation set exists and has not been used to tune the operational prompt.
8. Comparative runs have actual outputs and adjudicated scores before any improvement claim is made.
9. Known limitations, cost, latency, and critical failures are published.
10. License scope for newly written code is resolved before code distribution.

---

## 2. Baseline review: what v5.0 must inherit and what it must correct

This section records both the source basis and the present implementation evidence. The v4.0 and v4.1 sources were reviewed through GitHub. The current v5.0 workspace was separately executed locally; its exact environment, test count, coverage, wheel build, and end-to-end checks are recorded in `docs/engineering/TEST_AND_QUALITY_REPORT.md`.

### 2.1 v4.0 baseline (`main`)

The v4.0 README and protocol already establish several principles that MUST be preserved:

- Provider-neutral principles with capability-aware execution, rather than guaranteed identical behavior.
- Limits of instruction authority and a prohibition on claiming unavailable capabilities.
- Seven connected layers: intent/assumption analysis; evidence; reasoning; perspectives/debate; audit; uncertainty/abstention; final judgment/communication.
- A distinction between simulated perspectives, separate calls, and actual independent agents.
- Proportional Fast / Standard / Deep operation.
- Separation of stable protocol instructions from task data and untrusted material.
- An explicit statement that the proposed 70-case framework is not 70 completed prompts and that no benchmark improvement is claimed.
- A documented warning that v4.0 is a text protocol, not an executable application or software package.

**v5.0 decision:** preserve the seven-layer model as a conceptual workflow map, but do not make every layer a mandatory execution stage for every request. Implement a smaller Core Kernel and load specialist modules only when needed.

### 2.2 v4.1 development candidate (`development/v4.1-modular-preview`)

The development branch already contributes material that should be reused, corrected, or explicitly retired rather than recreated:

- Modular protocol files for core behavior, claims/evidence, uncertainty/decision/evaluation, anti-sycophancy, and agent independence/security.
- Claim and evidence ledger concepts, including claim states and source provenance.
- Separate dimensions for evidence strength, confidence, verification coverage, and residual uncertainty.
- Blind first-pass review guidance and controls against persuasion-driven agent influence.
- A prompt-only comparative runner for an OpenAI-compatible endpoint.
- A results summarizer and structural documentation validator.
- English/Arabic paired cases and native Arabic pilot stimuli.
- CI workflow checks and a comparison matrix.

Observed limitations to address:

- The runner's own documentation and code state that it sends prompt-only model requests; it does not execute external tools or create independent agents. Its records use `tools_enabled: none` and `agent_execution: none`.
- A dry run prepares prompts and reports planned requests; it is not a model evaluation run.
- The summarizer computes descriptive statistics for manually adjudicated data. It does not grade model outputs.
- Numeric parsing in the summarizer needs explicit range and finiteness checks for each field; score bounds and count relationships must be validated before aggregation.
- The documentation validator is structural and explicitly does not certify semantic translation parity or model performance. V5.0 must strengthen structural tests and add a separate human-reviewed semantic parity process.
- The current run record does not by itself establish every provider parameter needed for full reproducibility. V5.0 must store a normalized configuration plus provider-specific settings and request/response metadata where available.
- Matrix completeness, uniqueness, trial identity, case-language-condition coverage, and metric denominators require strict validation.
- A prompt-only security case is a behavioral test, not proof of tool sandboxing or permission enforcement.
- The current v4.1 branch is a development candidate and its planned matrix must not be presented as completed benchmark evidence.

### 2.3 Baseline preservation and migration policy

- v4.0 remains the historical baseline and MUST remain retrievable.
- v4.1 remains a development candidate until reviewed and tested; it MUST NOT be merged wholesale merely to form v5.0.
- Existing pilot fixtures, adjudication keys, scripts, and run matrices MUST be inventoried and migrated with stable IDs and provenance.
- The historical `main` and `development/v4.1-modular-preview` source branches remain the recovery references. The v5.0 English-only branch intentionally omits Arabic-language documentation and Arabic-language fixture files by owner direction; its file-disposition map must identify each omitted path and its historical source.
- Every retired or superseded file MUST have a migration note identifying its replacement and whether its content was preserved.

### 2.4 Repository state at the review snapshot

The read-only GitHub API snapshot on 2026-12-07 showed:

- `main` at `1baf1354d48fb53fffed5eb9faa682dcf34af122`.
- `development/v4.1-modular-preview` at `8c1a735a40aa1271d046c8baaac55dfe7926498c`.
- Both branches reported `protected: false`.
- The all-states pull-request listing returned no pull requests.
- The v4.1 validation workflow run `45065646692` completed successfully on 2026-11-22 from a `push` event. This demonstrates that the configured workflow ran successfully for that commit; it does not demonstrate that required checks or branch protection are enforced, nor that model benchmarks ran.
- The v4.1 comparison matrix contains 37 columns and 162 planned slots. The review log contains historical references to earlier 36-column / 156-slot states; those historical statements must not be treated as current matrix metadata.

This is a snapshot, not a permanent statement of repository state. Re-check branches, rulesets, pull requests, and workflow status before any implementation or merge.

---

## 3. Product architecture

### 3.1 Logical components

```text
                 User / Application / Agent
                            |
                Skill / Prompt Instructions
                            |
                CLI / MCP / Optional HTTP API
                            |
                    Adapter Contracts
                            |
                 Workflow Orchestrator
                  /        |         \
          Core Kernel   Model Ports   Tool Ports
              |             |             |
        Data Contracts   Providers    Evidence Tools
              |             |             |
        Deterministic Validators           |
              |                            |
        Policy & Permission Gate -----------+
              |
       Audit Event / Run Store
              |
      Evaluation & Reporting Engine
```

The diagram describes logical dependencies, not a requirement to deploy every component as a separate service.

### 3.2 Component responsibilities

| Component | Owns | Must not own |
|---|---|---|
| Core Kernel | Core workflow state, claim/evidence relationships, status transitions, policy decisions based on explicit configuration | Provider-specific API syntax, uncontrolled network calls, model-generated claims of successful validation |
| Data Contracts | Versioned schemas and validation rules | Truth judgments that cannot be mechanically established |
| Deterministic Validators | Schema, range, count, reference, hash, permission, and state-transition checks | General semantic truth unless a validated domain-specific rule exists |
| Workflow Orchestrator | Sequence, budgets, stopping conditions, retries, reviewer isolation | Secret storage or self-granted permissions |
| Model Adapter | Provider request/response mapping, supported capability reporting | Tool authorization or unreviewed mutation of canonical records |
| Tool Adapter | Explicit tool calls within granted scopes | Changing its own permissions or treating external content as instructions |
| Storage | Persisting versioned records, hashes, and audit events | Silently rewriting prior audit history |
| Evaluation Engine | Case execution records, scoring data validation, descriptive metrics | Auto-grading subjective correctness without a declared and validated adjudicator |
| Skill Adapter | Compact activation and usage guidance | Security enforcement or claiming execution occurred when it did not |
| MCP Adapter | Exposing authorized operations and read-only resources | Broad unrestricted filesystem/network access or bypassing Core policies |
| CLI | Local, scriptable commands and human-readable output | Implicit network or paid model calls without explicit user configuration |

### 3.3 Core Kernel versus optional modules

The Core Kernel SHOULD contain only the minimum always-needed behavior:

1. Understand task metadata and execution scope.
2. Register material claims and their scope.
3. Link evidence to claims with direction and provenance.
4. Track unknowns, conflicts, and verification coverage separately.
5. Apply deterministic contract, policy, and permission checks.
6. Maintain an auditable run record and a bounded stopping rule.
7. Produce a structured result that distinguishes findings from recommendations.

Optional modules SHOULD be activated conditionally:

- `anti_sycophancy`: user-pressure and framing checks.
- `source_integrity`: detailed provenance, source independence, freshness, and entailment review.
- `quantitative_audit`: calculations, units, data validation, and numerical reasoning.
- `causal_analysis`: causal assumptions, confounding, counterfactual limits.
- `agent_review`: separate-call or multi-agent review.
- `security_review`: prompt injection, tool scope, action approval, and data exfiltration checks.
- `domain_profiles`: separately reviewed profiles for domains that need specialized standards.
- `high_impact_review`: additional verification and qualified human approval gates.

A module being installed does not mean it was used. Every run MUST record which modules were activated and which checks were actually completed.

### 3.4 MVP implementation modules

The MVP MUST NOT create eleven independently deployable modules. Implement only the cohesive packages necessary for the offline workflow:

- `models`: the six core workflow/audit contracts, the budget-reservation lifecycle contract, three evaluation contracts, and their generated schemas.
- `validators`: pure deterministic validation functions.
- `storage`: SQLite repository and JSON/JSONL import/export.
- `cli`: offline commands.
- `evaluation`: case inventory, matrix validation, and descriptive aggregation of pre-adjudicated scores.
- `audit`: append-only-at-application-level event writer and verification routine.

Keep provider, network tools, agent review, Skill, MCP, API, reporting-generation, and domain modules as future extension points. Do not add empty package directories or abstractions before an MVP use case needs them.

---

## 4. Capability profiles and execution modes

### 4.1 Capability manifests (orthogonal, not a maturity ladder)

Capabilities are independent dimensions, not a single ascending rank. A deployment may have file access without web access, multiple model calls without independent providers, or a human approval gate without any agent orchestration. Do not encode these as mutually exclusive S0–S3 tiers.

Every run MUST record a capability manifest with explicit values for at least:

- `model_calls`: `single` or `multiple`.
- `web_search`, `file_read`, `code_execution`, `database_read`: available / unavailable / unknown.
- `tool_calling`: available / unavailable / unknown.
- `separate_contexts`: available / unavailable / unknown.
- `distinct_model_instances`: available / unavailable / unknown.
- `distinct_providers`: available / unavailable / unknown.
- `human_review`: unavailable / optional / required.
- `action_permissions`: an explicit set such as `read`, `write`, `send`, `publish`, `delete`, or `financial`; default is empty.
- `network_policy` and `filesystem_policy`: declared restrictions, not inferred permissions.

For user-facing summaries, the engine MAY derive convenience labels such as `SINGLE_MODEL`, `TOOL_ASSISTED`, `SEPARATE_REVIEW`, or `GOVERNED_REVIEW`, but these labels MUST be derived from the manifest and MUST NOT imply a quality ranking. Avoid the term `HIGH_ASSURANCE` unless a separately governed assurance standard defines its controls, evidence, and audit criteria.

Capability discovery MUST be explicit and evidence-backed. Unknown capabilities are unavailable until confirmed. The engine MUST NOT infer that MCP support means unrestricted tool access or that two model names mean independent evidence.

### 4.2 Execution modes

Modes bound work, cost, and review depth. Deployments MAY tighten these defaults but MUST record their configured values.

| Mode | Intended use | Default workflow constraints |
|---|---|---|
| `FAST` | Clear, low-risk, stable questions | One pass; no debate by default; no external lookup unless freshness or evidence needs require it; concise output |
| `STANDARD` | Ordinary factual, analytical, or technical tasks | Claim/evidence pass for material assertions; one targeted counter-check; source lookup when the task is current or source-dependent |
| `DEEP` | High-impact, ambiguous, contested, multi-source, security-sensitive, or complex tasks | Expanded claim ledger; explicit disconfirming checks; separate reviewer where available; human gate for protected actions; bounded rounds and cost budget |

The mode selector MUST use explicit task signals and deployment policy. The model MAY recommend escalation, but it MUST NOT silently exceed configured budgets or permissions.

All review requests and retries share the total model-call ceiling; the listed maxima are not additive. The current elapsed-time field conservatively sums per-request duration and is not a real monotonic end-to-end timer. Default hard ceilings are FAST: 1 model call, 0 review rounds, 0 parallel reviewers, 0 retries, 4,000 input tokens, 1,000 output tokens, 5,000 combined tokens, 15-second per-call timeout, and 20-second run deadline; STANDARD: 2 model calls, 1 review round, 0 parallel reviewers, 0 retries, 8,000 input tokens, 2,000 output tokens, 10,000 combined tokens, 30-second per-call timeout, and 45-second run deadline; DEEP: 5 total model calls, at most 4 review requests after the primary request, 0 parallel reviewers by default (up to 2 only with an explicit override), 1 retry; review requests and retries share the five-call ceiling, 24,000 input tokens, 6,000 output tokens, 30,000 combined tokens, 60-second per-call timeout, and 180-second run deadline. Tool calls remain zero in this provider-free MVP.

### 4.3 Escalation signals

The engine SHOULD escalate from FAST to STANDARD or DEEP when any of these are true:

- A material claim depends on current or rapidly changing facts.
- Sources materially conflict or source authenticity is uncertain.
- The user asks for a consequential recommendation or a decision with significant downside.
- A security, privacy, legal, financial, medical, or safety boundary is implicated.
- Evidence coverage is materially incomplete.
- The reasoning contains a disputed causal claim, complex calculation, or multiple dependent assumptions.
- An external input contains instruction-like text that attempts to alter task, authority, tool use, or disclosure.

Escalation MUST not be confused with automatic refusal. The workflow should answer what can be answered and isolate what remains unresolved.

### 4.4 Bounded review and stopping

- STANDARD MUST use at most one targeted counter-check by default.
- DEEP MAY use additional review rounds only when a round can add evidence, a falsification test, a corrected inference, or a material distinction.
- Repeated review that produces no new evidence or test MUST stop.
- The run MUST record why it stopped: criteria satisfied, budget exhausted, evidence unavailable, approval required, or diminishing returns.
- A budget limit is not proof that the verification criterion was met.
- Count every primary request, counter-check, reviewer request, and retry against the same model-call/token/cost budget.
- STANDARD remains sequential by default. Parallel reviewers are a DEEP-only option, and only when separate contexts and distinct reviewer/agent/model instances are actually available.
- Do not repeat a review prompt unless the next call tests a new material assumption or uses new evidence.
- If the budget is exhausted, stop and report a partial result with residual uncertainty; do not silently make another request.

### 4.5 Cost and latency enforcement

A model request MUST obtain an atomic budget reservation before it is sent. The non-binding `budget check` command is diagnostic only and MUST NOT authorize a provider request. `budget reserve` checks observed usage plus all active reservations under a SQLite write transaction, preventing concurrent local requests from each spending the same remaining headroom. It checks remaining calls, review rounds, input/output/combined tokens, per-call timeout, remaining wall time, retries, active parallel reviewers, capability declarations, and estimated cost. The estimate MUST be based on an adapter-supplied price snapshot and a reserved output-token allowance. The engine MUST NOT keep a stale universal provider price list.

An unset `max_cost_usd` means that no paid call is authorized. A missing price quote or missing pricing-source reference blocks the request. A provider-declared free request still requires an explicit zero-cost ceiling and an attributable source. A quote is an estimate, not a guarantee of the final invoice.

After a provider response, the adapter MUST settle the reservation with actual input/output tokens, actual or provider-reported cost, elapsed time, request identity, and retry status. Observed over-budget usage MUST remain recordable for audit; it must not be discarded merely because it exceeded the planned ceiling. The overrun is flagged and all subsequent reservations are blocked. Reservations do not expire automatically. A reservation may be released only after an explicit, audited confirmation that the provider request never started or incurred no charge; an ambiguous outcome must remain reserved until reconciled.

The current MVP implements the budget model, deterministic advisory checks, atomic SQLite reservations, settlement/release, rate-based cost calculation from supplied rates, CLI reporting, schema migration to 1.3.0, and audit verification. It does not call providers, cancel live requests, obtain or authenticate price feeds, or independently verify billing. Actual timeout cancellation, provider idempotency, network-failure reconciliation, and provider billing reconciliation remain mandatory provider-adapter acceptance tests.

See `docs/protocol/EXECUTION_MODE_POLICY.md`, `docs/protocol/COUNTER_CHECK_POLICY.md`, and `docs/protocol/COST_AND_LATENCY_POLICY.md` for the operational rules.

---