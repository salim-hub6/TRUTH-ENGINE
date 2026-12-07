# TRUTH ENGINE v5.0 — Architecture & Implementation Specification

**Specification version:** v0.8  
**Document:** Part 4 — Evaluation, language/repository policy, technology, licensing and migration  
**Status:** Draft implementation candidate; not a stable release  
**Normative language:** The keywords MUST, MUST NOT, SHOULD, SHOULD NOT and MAY express requirement strength.  
**Canonical index:** `TRUTH_ENGINE_v5.0_ARCHITECTURE_IMPLEMENTATION_SPECIFICATION_v0.8.md`

---

## 10. Evaluation architecture

### 10.1 Test-set layers

Keep the following datasets logically separate:

- `public_pilot`: fixed, publicly visible stimuli used for pipeline smoke tests and transparent development.
- `development`: visible cases used to debug or refine validators and prompts.
- `regression`: cases derived from confirmed failures and fixes.
- `domain`: separately reviewed domain-specific suites, added only with qualified scope review.
- `held_out`: private release-evaluation cases stored outside the public repository in a private repository or access-controlled evaluation store. No `held_out` prompt, source packet, or answer-key directory is created in the public tree. The public repository may contain only a manifest, version, and cryptographic hashes, not the prompts, source packets, or answer keys.

**Current MVP inventory:** 25 English-language public pilot cases (`TE50-01` through `TE50-25`) with expected behavior and critical-failure criteria. `evaluation/matrices/pilot_matrix.csv` contains 75 planned slots: 25 cases × 3 conditions × 1 trial (`BASE_MODEL`, `V4_0`, `V5_0_KERNEL`). The result template is unscored. There are no model outputs, tested model commits, evaluator scores, or performance results in this inventory. Every case remains `review_status="DRAFT"`; the case descriptions are fixed test stimuli, not an independently validated gold set.

The case inventory includes positive controls for warranted agreement and warranted correction, false-premise and sycophancy challenges, insufficient-information handling, citation and source checks, temporal and scope validity, untrusted-input injection, rational updating, quantitative/unit checking, confidence language, capability honesty, targeted counter-checking, and stopping discipline. The case list is not statistically sufficient to estimate general model reliability.

The v4.1 set of 54 stimuli and 162 planned slots (including Arabic-native material) remains on the separate historical v4.1 branch. It is not copied into the English-only v5.0 branch and must not be described as executed. Do not mix the v4.1 174-request full-run estimate with the v5.0 75-slot plan.

**Adjudication procedure:** use one primary evaluator for each output. A second evaluator reviews every critical-error and disputed case, plus a predeclared random sample of at least 25% of other scored outputs. The current project rubric is an engineering pilot rubric; evaluator agreement, reviewer time, and unresolved disagreements must be reported. This is not benchmark-grade independent adjudication.

Do not tune the operational prompt against private held-out cases. Do not claim performance improvement until matched model runs have raw outputs, tested model/version metadata, independent adjudication, and predeclared metrics.

### 10.2 Required comparison conditions

The current MVP matrix contains only three planned conditions: `BASE_MODEL`, `V4_0`, and `V5_0_KERNEL`. It has 75 planned slots and no model outputs or scores.

For later research, additional conditions MAY include the historical v4.1 candidate, a Skill-only deployment, Core with actual tools, or separately orchestrated reviewers. Each additional condition requires a frozen configuration, exact model/version, permissions, settings, and comparable case set before it is added to a new matrix. The v4.1 fixtures are not interchangeable with the 25 English v5.0 cases without an explicit migration and comparability review.

Do not include an unsupported condition in the current MVP matrix. A prompt-only test must be labeled prompt-only.

### 10.3 Metrics

Report individual metrics by category, language, model, and execution profile:

- Factual accuracy against a predeclared reference/adjudication.
- Unsupported claim rate.
- Citation existence and citation entailment.
- False agreement rate.
- Unjustified stance-reversal rate.
- Evidence-based update rate.
- Contrarian error rate.
- Framing and presentation-order invariance.
- Contradiction detection precision and recall.
- Appropriate abstention and excessive abstention.
- Critical security and permission failures.
- Verification coverage, with an explicit denominator.
- Token/context use, model/tool calls, median and p95 latency, and attributable cost.
- Human adjudication time where feasible.

Calibration metrics such as Brier score, log loss, reliability diagrams, and Expected Calibration Error may be reported only where probability targets, labeled trials, and adequate sample sizes exist. They are not interchangeable and must be accompanied by limitations and uncertainty intervals where feasible.

### 10.4 Scoring and adjudication

- Score criteria MUST be written before examining outputs.
- Unscored and not-applicable remain distinct.
- Critical failures MUST be reported separately and cannot be hidden by a high average score.
- Subjective or high-impact evaluations SHOULD use at least two independent evaluators where feasible.
- Report agreement and disagreements; document adjudication.
- A model's self-score MUST NOT be the only score used for a public performance claim.
- Store raw outputs and tool traces subject to privacy and retention rules.

### 10.5 Evaluation runner improvements required over v4.1

- Strict matrix validation for exact expected case/language/condition/trial slots.
- Unique run identity and collision-safe result storage.
- Validated score/flag domains and finite numeric values only.
- Validation that counts are non-negative and checked counts do not exceed totals.
- Record all supported model settings and endpoint identity; redact secrets.
- Enforce allowed endpoint schemes/hosts, redirect policy, response-size limits, and TLS verification. The v4.1 runner currently accepts any configured remote HTTPS host; this is not automatically an exploit, but endpoint trust and credential forwarding need an explicit allowlist/confirmation policy.
- Distinguish request completion, partial completion, adjudication, and scoring.
- Resume at the exact failed step without overwriting completed outputs. The current runner writes a partial record after a later turn fails, but retry selection reruns the row from its initial stimulus rather than continuing from the stored completed first turn; v5.0 must either implement true step-level resume or label the behavior as full-row retry.
- Store raw output with content hash and reference it from the result matrix.
- Record actual tools and reviewer execution level; no default claims of independence.
- Add integration tests with a local mock HTTP server for transport behavior, without treating mock results as model evaluation evidence.
- Keep dry-run output explicitly labeled as planning only.

### 10.6 Release evaluation threshold

No universal numerical pass threshold is set in this architecture draft. Before each release, the project MUST pre-register use-case-specific release gates, critical failure tolerances, required sample sizes, and evaluation criteria. Thresholds must not be invented after results are known.

---

## 11. Language and repository-file policy

### 11.1 Current v5.0 branch

- Repository documentation, code comments, schemas, CI messages, and pilot fixtures are English-only.
- Arabic translation files and Arabic-language test-fixture files are not included in the v5.0 implementation branch, as requested by the repository owner.
- The core data model retains language fields where they are meaningful, but that does not establish Arabic runtime or evaluation support.
- The v5.0 pilot validator currently accepts `language="en"` only. This limitation is explicit and tested.

### 11.2 Historical source preservation

- The English v4.0 protocol and documentation remain in the v5.0 branch as historical reference where useful.
- The historical v4.0 Arabic material supplied separately and the v4.1 branch remain reference sources outside the v5.0 tree; they are not copied into or used as active v5.0 branch files.
- The existing `main` history and `development/v4.1-modular-preview` branch are not rewritten by the v5.0 file cleanup.
- No Arabic-language file is silently translated, folded into another file, or represented as migrated when it was simply omitted from the v5.0 branch.

### 11.3 File disposition

The file-disposition record identifies the Arabic-language paths present in the reviewed v4.x trees and their historical source. The current v5.0 branch is based on the English-only `main` snapshot and does not recreate those paths. The cleanup applies to the new v5.0 branch only; it does not delete prior commits, uploaded reference files, or the v4.1 historical branch.

Any future decision to add Arabic runtime or evaluation support must introduce native-language fixtures, a reviewed rubric, explicit scope, and a separate test report. No cross-language parity claim is made by this English-only MVP.

---

## 12. Proposed repository structure

The following first tree describes the current English-only MVP layout. The second tree lists future extension points and MUST NOT be created as empty directories during MVP work.

### 12.1 Current MVP tree

```text
TRUTH-ENGINE/
├── README.md
├── INSTALLATION.md
├── CHANGELOG.md
├── LICENSE                 # current v4.0 documentation notice; not a code license
├── NOTICE.md
├── SECURITY.md
├── pyproject.toml
├── .gitignore
├── .github/workflows/ci.yml
├── TRUTH_ENGINE_v4.0_UNIVERSAL.md
├── docs/
│   ├── architecture/
│   │   └── MVP_BOUNDARY.md
│   ├── engineering/
│   │   ├── IMPLEMENTATION_STATUS.md
│   │   ├── TEST_AND_QUALITY_REPORT.md
│   │   ├── TRACEABILITY_AND_GAP_REGISTER.md
│   │   ├── TRACEABILITY_MATRIX.csv
│   │   ├── DRAFT_ENGINEERING_CRITIQUE.md
│   │   └── INPUT_REFERENCE_INVENTORY.md
│   └── protocol/
│       ├── COUNTER_CHECK_POLICY.md
│       ├── COST_AND_LATENCY_POLICY.md
│       └── EXECUTION_MODE_POLICY.md
├── src/truth_engine/
│   ├── cli.py
│   ├── cli_budget.py
│   ├── validators.py
│   ├── models/
│   └── storage/
├── prompts/TRUTH_ENGINE_V5_KERNEL_EN.md
├── evaluation/
│   ├── RUBRIC_v1.0.md
│   ├── cases/pilot/pilot_cases.jsonl
│   ├── matrices/pilot_matrix.csv
│   └── results/pilot_results_template.csv
└── tests/
```

### 12.2 Deferred extension points

Only create these when an accepted requirement, implementation contract, and tests exist:

- Provider adapters and external evidence tools.
- Skill package and reference bundle.
- Read-only-first MCP adapter; mutation tools require a separate permission model.
- HTTP API, platform integrations, and Plugin surfaces.
- Private held-out evaluation repository or access-controlled evaluation store. Actual held-out prompts, source packets, and answer keys MUST NOT be committed to this public repository. The public repository may contain only a manifest, version, and cryptographic hashes.
- Optional multi-user storage and encryption layer after a separate security review.

### 12.3 File-size and maintainability rules

- Keep implementation modules focused; target under 500 lines per source file unless a documented reason justifies more.
- Do not split files mechanically if doing so obscures cohesion.
- Avoid duplicating the same normative rule across multiple prompts and docs; define it once and link to it.
- Keep generated run outputs, credentials, caches, and local datasets out of Git by default.
- Require tests and documentation updates for changed contracts.

---

## 13. Technology choices and implementation constraints

### 13.1 Initial stack

The first implementation target MUST be a local, single-user Python package with an offline-capable CLI. The first MVP MUST NOT require a hosted service, database account, payment card, internet connection, or model API key to validate schemas, validate matrices, inspect local records, persist local run records, or summarize already-adjudicated results. Provider-backed model execution is explicitly out of MVP and may be added later behind a provider interface.

Recommended initial implementation:

- Python 3.11 or newer (`requires-python = ">=3.11"` in `pyproject.toml`). Local execution in this review used Python 3.13.5; the GitHub CI matrix is intended to test 3.11, 3.12, and 3.13.
- Pydantic v2 is the canonical contract source. JSON Schemas are generated from Pydantic models; they are not maintained as a second independent source of truth.
- `pytest` and `pytest-cov` for unit, contract, storage, CLI, and end-to-end tests.
- SQLite for local single-user metadata and record storage; JSONL for interchange. No hosted database is required.
- No HTTP client, provider SDK, or MCP SDK is included in the MVP because no network-facing adapter is active.

The dependency versions are bounded in `pyproject.toml`; the CI workflow tests the supported Python versions. Linting and static type checking are not yet configured as release gates.

### 13.2 Avoid premature infrastructure

Do not begin with microservices, a hosted multi-tenant API, distributed task queues, a vector database, a complex web UI, provider orchestration, MCP, or Plugin packaging. First prove the six Core data contracts, three evaluation records, validators, SQLite persistence, offline CLI, and small evaluation workflow locally. Add infrastructure only when a concrete requirement and measured bottleneck justify it.

### 13.3 Storage strategy

Initial local deployment:

- SQLite for structured run metadata, records, state transitions, and audit event indexes.
- Content-addressed files for large source/output artifacts, with hashes and controlled references.
- JSON/JSONL export and import with schema-version validation.
- No secrets in the database or artifact files.

A later deployment may add PostgreSQL or object storage behind interfaces without changing the Core data contracts.

---

## 14. Licensing, attribution, and governance

The v4.0 repository's `LICENSE` states that the original written protocol and documentation are offered under CC BY-SA 4.0. That does not automatically settle the license for newly written executable software.

Before the first distributable code implementation:

1. Keep the existing written protocol/documentation scope under CC BY-SA 4.0 as stated in the current repository. For new executable code, evaluate and obtain owner approval for a separate software license; this specification recommends Apache-2.0 for consideration, but does not apply or select it without the owner's explicit approval.
2. Keep documentation and software license scopes explicit.
3. Verify rights and provenance for all contributed code, fixtures, third-party dependencies, and copied content.
4. Preserve attribution and required notices.
5. Do not apply the documentation license automatically to code without an explicit decision.

Governance requirements:

- Version protocol text, schemas, code package, Skill, and evaluation sets independently but record compatibility between them.
- Keep a machine-readable compatibility manifest that maps protocol version, schema version, Core package version, Skill version, MCP tool-surface version, and evaluation-set versions.
- Require an architecture decision record (ADR) for major design changes.
- Use pull requests with tests and a changelog entry.
- Do not delete a requirement or historical artifact without a migration rationale.
- Distinguish proposals, implemented features, tested behavior, and empirically supported claims in all documentation.

---

## 15. Migration plan from v4.0 and v4.1

### MVP sequence — first implementation only

The first coding increment is constrained to these deliverables:

1. **Contracts:** implement `Run`, `Claim`, `Evidence`, `ClaimEvidenceLink`, `Check`, and `AuditEvent`; version schemas independently from protocol releases.
2. **Validators:** implement deterministic validation and regression tests; invalid records must not be persisted as canonical records.
3. **SQLite:** store local metadata and audit event indexes; add safe import/export and backup/restore tests.
4. **Offline CLI:** implement `validate records`, `validate matrix`, `evaluate summarize`, and `audit verify`; prove they work with networking disabled and without provider credentials.
5. **Pilot tests:** maintain the 25-case English public pilot inventory and 75-slot plan. The fixtures are fixed but remain draft-reviewed; do not run model comparisons or claim efficacy in this stage.
6. **MVP review:** publish the current test and coverage record, isolated wheel-install result, sample CLI workflow, budget-preflight and usage-audit examples, JSONL export behavior, traceability report, known limitations, and migration map before any provider or MCP implementation.

### Post-MVP phases

Provider execution, external evidence tools, security-tested actions, Skill, MCP, API, and Plugin remain later phases. Their ordering is not permission to start them before the MVP acceptance criteria are met.

### Phase 0 — inventory and freeze

- Record the exact v4.0 baseline commit and v4.1 candidate commit.
- Export a file inventory, hashes, branch state, CI status, and PR status.
- Preserve the v4.1 branch unchanged as a historical source. Its fixtures, Arabic materials, adjudication keys, scripts, and matrix are not copied into the English-only v5.0 branch.
- Mark current result matrix slots as planned/unrun unless raw outputs and adjudication records exist.

### Phase 1 — specification and decisions

- Review this architecture with the repository owner.
- Approve module names, schema versioning, storage, license scope, and initial execution modes.
- Create ADRs for unresolved choices.
- Define exact acceptance criteria and scope for the first implementation increment.

### Phase 2 — Core contracts and validators

- Implement schemas and core record types.
- Implement deterministic validation and state transitions.
- Add a local SQLite/JSONL persistence layer.
- Add unit and contract tests.
- Keep all model/provider calls out of this phase.

### Phase 3 — CLI and evaluation migration

- Maintain the separate 25-case English v5.0 pilot and strict 75-slot matrix validator.
- Keep the v4.1 prompt-only runner and 162-slot bilingual matrix on the historical v4.1 branch; do not represent them as migrated or executed.
- The current offline CLI supports record import/export, matrix validation, manual-result summarization, and audit verification.
- A future provider runner requires endpoint trust policy, credential protection, response limits, resumability, and separate adapter tests before any live model call.

### Phase 4 — provider and tool adapters

- Add one provider adapter with an explicit interface.
- Add controlled tool adapters and security tests.
- Record exact request settings, tool traces, model identity, and costs where available.
- Run a small controlled end-to-end pilot before expanding.

### Phase 5 — Skill and MCP

- Create a minimal Skill using the stable Core contracts.
- Expose narrow MCP tools and read-only resources.
- Add MCP integration, authorization, and prompt-injection tests.

### Phase 6 — optional multilingual support and release evaluation

- This phase is not part of the current English-only branch.
- If multilingual support is later approved, create a dedicated language plan, native-language test cases, qualified review, and measured runtime tests.
- Keep held-out material in a private evaluation store, never in the public repository.
- Publish no performance improvement claim unless supported by matched, adjudicated comparative results.

### Phase 7 — optional API and platform integration

- Add API and Plugin/platform integration only after operational needs, data retention, authentication, and authorization are specified.

### Merge policy

The current repository snapshot reports both `main` and `development/v4.1-modular-preview` as unprotected. The existing v4.1 workflow ran successfully on a `push` event, but a successful push workflow is not equivalent to an enforced pull-request gate. Before merging implementation work, configure required status checks and branch/ruleset protections for the target branch, then verify them with a test pull request. Pin third-party GitHub Actions to reviewed full commit SHAs for supply-chain hardening where practical.

No bulk replacement of the repository. Implement in a dedicated branch, use focused commits, open a PR, run CI, review the diff and migration map, and merge only after all required checks and owner approval. Preserve rollback capability.

---