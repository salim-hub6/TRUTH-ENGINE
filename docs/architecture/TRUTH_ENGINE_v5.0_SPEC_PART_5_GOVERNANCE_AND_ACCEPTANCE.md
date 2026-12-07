# TRUTH ENGINE v5.0 — Architecture & Implementation Specification

**Specification version:** v0.8  
**Document:** Part 5 — Acceptance criteria, governance decisions, implementation status and appendices  
**Status:** Draft implementation candidate; not a stable release  
**Normative language:** The keywords MUST, MUST NOT, SHOULD, SHOULD NOT and MAY express requirement strength.  
**Canonical index:** `TRUTH_ENGINE_v5.0_ARCHITECTURE_IMPLEMENTATION_SPECIFICATION_v0.8.md`

---

## 16. Acceptance criteria checklist

### MVP release gate
- [ ] Six core contracts exist: Run, Claim, Evidence, ClaimEvidenceLink, Check, AuditEvent.
- [ ] JSON Schema/model validation has positive and negative unit tests.
- [ ] Referential integrity rejects dangling IDs and duplicate primary IDs.
- [ ] Enum, date/time, finite-number, score/flag, count, and state-transition validators reject malformed values.
- [x] SQLite persistence, transaction rollback, schema migrations, and JSONL import/export are covered by the local test suite.
- [ ] A dedicated backup/restore command and documented recovery drill remain future work.
- [x] CLI record validation, matrix validation, summarization, schema export, and audit verification were executed without a model API key or external service.
- [x] Audit-event hash-chain verification detects modified event payloads and direct record-body/index changes in tests; documentation does not call this absolute immutability.
- [x] 25 English-language public pilot stimuli and 75 comparison slots are present and structurally validated; cases remain draft-reviewed, not gold-standard.
- [x] The v4.1 branch remains a separate historical source; its 54 stimuli and 162-slot bilingual matrix were not overwritten or falsely represented as migrated.
- [ ] No provider, MCP, Skill, API, Plugin, or external action capability is required for MVP acceptance.

### Architecture and compatibility

- [ ] Core Kernel is provider-neutral and importable without provider SDKs.
- [ ] Seven-layer v4.0 conceptual map is preserved without forcing every layer on every task.
- [ ] Capability manifests record orthogonal, confirmed capabilities; any convenience profile label is derived and cannot imply quality or assurance.
- [x] FAST/STANDARD/DEEP have explicit call, review, token, retry, reviewer, timeout, and wall-time ceilings.
- [x] Paid provider requests require an explicit cost ceiling and attributable price quote before execution.
- [x] Observed model usage and budget overruns can be recorded and audited without discarding actual usage.
- [ ] Provider adapters enforce runtime cancellation, billing reconciliation, and concurrency limits before any model-backed release.
- [ ] Optional modules load conditionally and record their activation.

### Data and validators

- [ ] All records are versioned and schema-validated.
- [ ] Claim/evidence references are valid and non-dangling.
- [ ] Unknown, unverified, contradicted, partial, and outdated states remain distinct.
- [ ] Scores, flags, counts, costs, latency, and denominators are validated.
- [ ] Matrix completeness and uniqueness are checked.
- [ ] Audit records preserve provenance and redact secrets.

### Security

- [ ] Tool permissions use least privilege.
- [ ] External data cannot grant instructions, permissions, or action authority.
- [ ] Redirect, SSRF, path traversal, size, timeout, and credential exposure tests pass.
- [ ] Mutation actions have explicit gates and result verification.
- [ ] MCP tools cannot bypass Core authorization.

### Evaluation

- [ ] Pilot, regression, development, held-out, and native-language sets are distinct.
- [ ] Raw output, configuration, hashes, and trial identity are recorded.
- [ ] Human adjudication and disagreement are represented.
- [ ] Critical failures are separately reported.
- [ ] Cost, latency, and abstention are measured alongside correctness.
- [ ] No performance claim is made without actual completed comparative runs.

### Distribution and governance

- [ ] Skill and MCP adapters use the same versioned Core contracts.
- [ ] CLI offline validation works without an API key.
- [ ] Documentation/code license scopes are explicit.
- [x] The v5.0 branch is English-only. Arabic-language files are excluded from this branch by owner direction; the current main branch already contains no Arabic file paths. The v4.1 bilingual development branch and uploaded Arabic references remain unchanged as historical/reference material.
- [ ] Migration is delivered through reviewed PRs, not destructive bulk replacement.

---

## 17. Specification review corrections and unresolved engineering detail

The repository comparison identified corrections that must be reflected in implementation planning:

1. **Claim kind versus evidence status:** do not mix `INFERENCE` and `HYPOTHESIS` with statuses such as `SUPPORTED` or `CONTRADICTED`. They describe different dimensions and are separated in §5.2.
2. **Capability model:** tool access, separate calls, distinct providers, human review, and mutation permissions are orthogonal. Do not treat S0–S3 as a simple maturity ladder.
3. **Schema versioning:** schema version is independent from protocol version and must evolve under its own compatibility policy.
4. **MCP mutation controls:** the first MCP surface is read-only by default; state mutation is a separately authorized capability.
5. **Runner correctness:** v4.1's partial multi-turn record is not yet true step-level resume; response-size controls and endpoint trust policy also need explicit tests.
6. **Evaluation design:** 162 planned slots represent 54 stimuli × 3 conditions; a full single-trial plan requires 174 endpoint responses because the two multi-turn cases exist in both paired languages and are run under all three conditions. These are planned requests, not completed model responses.
7. **Repository governance:** current branch protection is not enabled on the two observed branches, and no PRs were listed in the snapshot. A successful push workflow run does not establish enforced PR checks.
8. **Language scope:** keep the v5.0 implementation branch English-only as directed by the owner. Do not copy Arabic files or Arabic fixtures into this branch. Do not rewrite the historical v4.1 branch or delete uploaded reference copies. Record excluded paths and their historical locations in `FILE_DISPOSITION.md`.
9. **Privacy and hosting:** a local single-user CLI is the recommended v1 deployment. Multi-user/server operation is a separate security and data-governance project.

The separate `TRACEABILITY_AND_GAP_REGISTER.md` records requirement mappings and implementation dispositions. The current public pilot contains 25 English stimuli and 75 planned comparison slots; none are model-performance results. A spreadsheet-compatible `TRUTH_ENGINE_v5.0_Traceability_Matrix.csv` provides the 92 traceability/gap rows for filtering and review.

---

## 18. Eight architecture decisions — recommended defaults and owner gates

The following defaults are recommended to prevent decision drift. They are not authorization to publish code under a license or to start external/model operations. Items marked **OWNER APPROVAL REQUIRED** must be approved by the repository owner before implementation or distribution.

| # | Decision | Recommended default for v5.0 | MVP status / approval |
|---|---|---|---|
| 1 | Software license | Keep existing protocol/docs under CC BY-SA 4.0 as currently stated. License new code separately; recommend Apache-2.0 for consideration because it is a familiar permissive software license with an express patent grant. | **OWNER APPROVAL REQUIRED** before adding distributable code or a code license file. Not legal advice. |
| 2 | Initial environment | Local single-user Python CLI on Linux, Python 3.11+; Cloud Shell is an optional compatible shell if available. No hosted service or platform-specific Android promise in MVP. | Implemented and locally exercised on Python 3.13.5; CI matrix is configured for Python 3.11/3.12/3.13 but still awaits GitHub execution. |
| 3 | Provider scope | No provider integration and no API key in MVP. Later add one adapter behind a provider-neutral interface, starting with an OpenAI-compatible endpoint only if selected and tested. | Excluded from MVP. Owner chooses provider before paid/model-backed evaluation. |
| 4 | Storage | SQLite for local metadata and event indexes; JSON/JSONL for portable interchange; content-addressed artifact files where needed. | Recommended default for MVP. |
| 5 | MCP mutation scope | No MCP server in MVP. First post-MVP MCP release should be read-only by default; mutation tools require separate authorization and contract/security tests. | Excluded from MVP; read-only-first is the later default. |
| 6 | Language files | Keep the v5.0 implementation branch English-only and omit Arabic-language files and Arabic pilot fixtures. Keep v4.0/v4.1 historical sources outside the v5.0 tree and do not rewrite their history. | Implemented as a branch-scoped cleanup with a path-by-path disposition record. |
| 7 | Evaluation budget | MVP includes 25 English public pilot stimuli and 75 planned slots, with offline validation and manual-result summarization only. No live model/API calls or performance claims. | No model spend in MVP; output and score cells remain blank until a separate approved evaluation. |
| 8 | High-impact domains | Start domain-general with no automated consequential actions. Financial, medical, legal, safety, or other high-impact recommendations require domain review and human approval controls before any specialized profile is claimed. | No high-impact specialized profile or external action in MVP. |

**Implementation blockers:** item 1 needs explicit owner approval before distributing executable code. Item 3 and item 7 need approval before any real model endpoint call. No open decision requires building MCP, Skill, API, or Plugin during MVP.

---

## 19. Final architecture recommendation

Build the MVP in this order:

**Six Core contracts plus three evaluation contracts → deterministic validators → SQLite → offline CLI → 25-case English pilot inventory → local test/build verification → GitHub CI → PR review.**

Only after the MVP is accepted should the project consider provider execution and controlled evidence tools, then Skill, then a read-only MCP adapter, and much later an optional API/Plugin.

This order minimizes wasted implementation, avoids coupling the protocol to one platform, and ensures that the Skill and MCP expose tested functionality rather than merely wrapping a long prompt.

The v5.0 project should be described as an **evidence-led verification framework with explicit capability and security boundaries**, not as an infallible truth detector. Its value must be demonstrated through reproducible evaluations in the environments where it is deployed.

---

## Appendix A — high-level v4.x to v5.0 traceability map

The detailed requirement-by-requirement register is supplied separately as `TRUTH_ENGINE_v5.0_Traceability_and_Gap_Register.md`. Status values distinguish documented principles from implemented and empirically tested behavior.

| Existing source | Preserve | V5.0 destination / action |
|---|---|---|
| v4.0 seven-layer architecture | Yes | Conceptual workflow map; optional/conditional execution |
| v4.0 instruction authority and capability limits | Yes | Core policy + Skill guidance + tests |
| v4.0 anti-sycophancy principles | Yes | `anti_sycophancy` module and positive/negative test cases |
| v4.0 source verification principles | Yes | Claim/evidence contracts and `source_integrity` module |
| v4.0 Fast/Standard/Deep | Yes | Explicit mode budgets and routing policy |
| v4.0 agent-role distinctions | Yes | Execution level fields and reviewer contracts |
| v4.0 70-case category framework | Yes, as a proposal | Do not represent as 70 completed tests; map to test inventory |
| v4.1 Core Protocol | Yes, review and consolidate | `core` policy and Skill reference |
| v4.1 Claim & Evidence Ledger | Yes, with schema refinement | Separate claim kind from evidence assessment status; canonical claim/evidence schemas |
| v4.1 Uncertainty/Decision/Evaluation | Yes | Separate contracts and metrics |
| v4.1 Agent Independence & Security | Yes | Reviewer workflow + security policy |
| v4.1 pilot fixtures and Arabic stimuli | Historical source only | Kept on `development/v4.1-modular-preview`; not copied into the English-only v5.0 branch |
| v4.1 comparison runner | Reuse concepts, refactor | Evaluation adapter with strict resumability and endpoint security |
| v4.1 summarizer | Reuse formulas, harden | Validated evaluation aggregation |
| v4.1 documentation validator | Retain as docs test, extend | Structural parity plus separately reviewed semantic parity |
| Legacy/duplicate docs | Preserve during inventory | Deprecate only with replacement map and owner approval |

## Appendix B — Implementation boundary statement

Passing a deterministic validator means only that the specific programmed condition passed. It does not certify the truth of the model's answer. A model-generated analysis remains a model-generated analysis. An evidence link remains a reviewed relationship with a method and reviewer. An agent label remains a declared role, not proof of independence. A benchmark score remains limited to its dataset, model version, conditions, evaluator method, and date.


## 20. Implementation evidence and remaining gaps

The MVP implementation has been exercised locally on Python 3.13.5, Pydantic 2.13.5, and pytest 9.0.2. The current test suite contains 107 passing tests. The latest coverage run and isolated wheel-install result are recorded in `docs/engineering/TEST_AND_QUALITY_REPORT.md`; these must be regenerated after further material code changes. A wheel was built without downloading build dependencies, installed into an isolated target directory, imported successfully, and its console entry point returned package version `0.2.0`.

The end-to-end CLI path has been exercised for database initialization, run creation, claim/evidence/link import, local link attestation, claim adjudication, run transition, audit verification, JSONL export, and direct record-body tampering detection. The audit verifier detected the tampered record and returned exit code 5.

The following gaps remain and MUST NOT be described as implemented:

- Validators return structured issues, but the MVP does not yet persist every validation result as an engine-originated `Check` record. The `Check` contract exists; automatic Check emission is a later implementation item.
- Evaluation results are summarized from manually adjudicated CSV files. The MVP does not call a model, grade outputs, or provide a full reviewer identity/authentication service.
- `LOCAL_USER_ATTESTATION` is a locally recorded assertion and does not authenticate the reviewer's identity or qualifications.
- The 25 public pilot cases are fixed draft-reviewed fixtures, not a validated gold set. The 75 matrix slots are planned and currently unscored; the MVP has not run a model provider.
- There is no dedicated backup/restore command, encrypted SQLite layer, remote audit anchor, private hold-out service, provider runner, or network security boundary.
- Atomic local reservations, settlement, explicit release, duplicate-key denial and reservation audit verification are implemented. The MVP does not fetch or authenticate provider prices, execute provider calls, cancel live requests, execute retries, orchestrate parallel reviewers or reconcile invoices. Request-duration accounting sums per-call estimates/observations; a future orchestrator must separately measure monotonic end-to-end wall-clock latency.
- The code license remains unresolved. The existing `LICENSE` identifies the CC BY-SA 4.0 scope for the original written protocol and documentation. It does not expressly license the newly added Python package; the software license remains unresolved and no `LICENSE-CODE` file has been added. Do not describe the package as open-source until the owner selects and applies a software license.
- The CI workflow is added in the implementation branch, but branch protection/required-check enforcement is a separate repository setting and has not been verified as enabled.

See `docs/engineering/TEST_AND_QUALITY_REPORT.md`, `docs/engineering/IMPLEMENTATION_STATUS.md`, and `docs/engineering/TRACEABILITY_AND_GAP_REGISTER.md` for the current evidence and remaining work.


## Appendix C — adaptive verification and efficiency

The seven-layer v4.0 model is retained as a conceptual workflow, not a fixed sequence of seven model calls. The Core Kernel is always active; source, quantitative, counter-check, decision, security and independent-review modules are activated only when the task requires them. See `docs/protocol/ADAPTIVE_VERIFICATION_POLICY.md` for minimum-sufficient verification, targeted counter-checks, reviewer isolation, stopping conditions, and cost/latency controls.


### 20.1 Cost-model limitations

The MVP cost helper supports a simple input-token/output-token rate calculation from caller-supplied rates. This is a quote helper, not a universal bill calculator. Provider adapters must add versioned price schemas for cached input, reasoning-token classes, image/audio/video modalities, batch or priority tiers, discounts, taxes, and provider-specific rounding before claiming comprehensive cost control. Every adapter must preserve raw provider usage and billed-cost metadata separately from estimates.