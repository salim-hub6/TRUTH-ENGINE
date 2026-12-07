# TRUTH ENGINE v5.0
## Requirement Traceability and Gap Register

**Document status:** Draft v0.3 — implementation, budget/latency and provider-pricing traceability, 2026-12-07  
**Repository:** https://github.com/salim-hub6/TRUTH-ENGINE  
**Baseline:** `main` current branch start `13a4710f32299b2ff3f73677cb73ac318ca3deee` (historical v4.0 baseline `1baf1354d48fb53fffed5eb9faa682dcf34af122`); `development/v4.1-modular-preview` `8c1a735a40aa1271d046c8baaac55dfe7926498c`  
**Purpose:** Map v4.0 requirements and v4.1 development work to v5.0 decisions before implementation.  
**Scope limitation:** This is a requirement-level semantic traceability review of the published v4.0 protocol, the reviewed v4.1 modules/scripts/evaluation assets, and the v5.0 draft. It is not a claim that every line has been executed, nor does it certify semantic translation parity or security effectiveness.

---

## 1. Status definitions

| Code | Meaning |
|---|---|
| **E — Existing** | Explicitly present in the source material. This does not mean software enforcement or empirical validation exists. |
| **P — Partial** | Present in principle or partially specified, but incomplete, ambiguous, duplicated, or not fully operationalized. |
| **N — Not present** | Not located in the reviewed source/version. |
| **C — Conflict / defect** | A contradiction, stale count, implementation mismatch, or concrete validation gap was identified. |
| **T — Tool exists, capability limited** | A script, workflow, or test artifact exists, but its scope is narrower than the requirement might imply. |
| **NEW** | A v5.0 design requirement not explicitly established as a v4.x implementation capability. |

**Important distinction:** `E` in v4.0 often means “documented as protocol guidance”; it does not mean “implemented in executable code.” The v4.0 installation guide explicitly describes v4.0 as a text-based protocol, not an executable application.

## 2. Primary source inventory reviewed

### v4.0 (`main`)

| Source | Reviewed scope | Repository link |
|---|---|---|
| Universal protocol | Full document structure and its 48 numbered sections / 7-layer architecture | [TRUTH_ENGINE_v4.0_UNIVERSAL.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/main/TRUTH_ENGINE_v4.0_UNIVERSAL.md) |
| README | Project claims, architecture, compatibility, evaluation disclosure, license scope | [README.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/main/README.md) |
| Installation guide | Deployment limits, setup, operational modes, troubleshooting | [INSTALLATION.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/main/INSTALLATION.md) |
| Evaluation guide | 70-case category proposal, rubric, metrics, run record, reporting | [EVALUATION_GUIDE.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/main/evaluation/EVALUATION_GUIDE.md) |
| Arabic README and protocol | Official language position, Arabic protocol source, parity claims | [README_AR.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/main/README_AR.md) · [Arabic protocol](https://github.com/salim-hub6/TRUTH-ENGINE/blob/main/translations/ar/TRUTH_ENGINE_v4.0_UNIVERSAL_AR.md) |
| License notice | Current CC BY-SA 4.0 scope for original written protocol/docs | [LICENSE](https://github.com/salim-hub6/TRUTH-ENGINE/blob/main/LICENSE) |

### v4.1 (`development/v4.1-modular-preview`)

| Source | Reviewed scope | Repository link |
|---|---|---|
| Development README and gap matrix | Module inventory, language policy, candidate/release status | [v4.1 README](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/development/v4.1/README.md) · [Source gap matrix](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/development/v4.1/SOURCE_GAP_MATRIX_EN.md) |
| Core protocol | Mission, authority, modes, claims, evidence, reasoning, falsifiability, review, security, stopping | [CORE_PROTOCOL_EN.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/protocol/v4.1/CORE_PROTOCOL_EN.md) |
| Anti-sycophancy module | Constructive critical partnership, ten failure modes, positive controls | [ANTI_SYCOPHANCY_AND_CRITICAL_PARTNERSHIP_EN.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/protocol/v4.1/ANTI_SYCOPHANCY_AND_CRITICAL_PARTNERSHIP_EN.md) |
| Claim/evidence ledger | Claim states, evidence provenance, six source-integrity checks, contradiction handling | [CLAIM_AND_EVIDENCE_LEDGER_EN.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/protocol/v4.1/CLAIM_AND_EVIDENCE_LEDGER_EN.md) |
| Uncertainty/decision/evaluation | Four separate quantities, abstention, metrics, release governance | [UNCERTAINTY_DECISION_AND_EVALUATION_EN.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/protocol/v4.1/UNCERTAINTY_DECISION_AND_EVALUATION_EN.md) |
| Agent independence/security | Reviewer separation, blind first pass, agent persuasion, prompt injection, least privilege | [AGENT_INDEPENDENCE_AND_SECURITY_EN.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/protocol/v4.1/AGENT_INDEPENDENCE_AND_SECURITY_EN.md) |
| Comparative fixtures/matrix | 54 stimuli and 162 planned comparison slots | [TEST_FIXTURES_v4.1.jsonl](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/evaluation/TEST_FIXTURES_v4.1.jsonl) · [Run matrix](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/evaluation/COMPARATIVE_RUN_MATRIX_v4.1.csv) |
| Runner/summarizer/validator | Prompt-only transport, manual-score aggregation, structural checks | [Runner](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/scripts/run_comparative_eval.py) · [Summarizer](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/scripts/summarize_comparative_runs.py) · [Validator](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/scripts/validate_v4_1_docs.py) |
| Semantic parity log | Internal language review, known corrections, remaining independent review | [SEMANTIC_PARITY_REVIEW_LOG.md](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/development/v4.1/SEMANTIC_PARITY_REVIEW_LOG.md) |
| CI workflow | Push/PR triggers and validation steps | [v4.1-validation.yml](https://github.com/salim-hub6/TRUTH-ENGINE/blob/development/v4.1-modular-preview/.github/workflows/v4.1-validation.yml) |

---

## 3. v4.0 requirement traceability

| ID | Requirement / concept | v4.0 source | v4.0 status | v4.1 status | v5.0 action | MVP? |
|---|---|---|---|---|---|---|
| V40-01 | Respect instruction authority and platform safety limits | Compatibility guide; §§1–3 | E | E, more operational | Preserve as non-overridable deployment boundary; add adapter tests | Partial |
| V40-02 | Do not claim unavailable tools, memory, web, or agents | Compatibility guide; §4 | E | E | Record declared vs actually used capabilities in run metadata | Yes, minimal metadata |
| V40-03 | Provider-neutral principles, capability-aware execution | Compatibility guide; §§1–5 | E | E | Replace vague universal compatibility claims with capability manifests | Yes, metadata only |
| V40-04 | Seven-layer workflow architecture | Part II, Layers 1–7 | E | E, consolidated | Preserve as conceptual map; do not make all seven mandatory stages | Documented only |
| V40-05 | Proportional Fast / Standard / Deep modes | Part III, §4; installation guide | E | E, better stop rules | Keep modes; use explicit bounded budgets | Minimal mode field |
| V40-06 | Decide when current/external research is required | §5 | E | E, temporal validity expanded | Preserve as workflow policy; actual search tools later | No network in MVP |
| V40-07 | Anti-sycophancy and constructive critical partnership | Part IV, §§6–9 | E | E, expanded to ten modes and positive controls | Keep as core protocol module and pilot cases | Test inventory only |
| V40-08 | Distinguish sycophancy from rational updating | §§8–9 | E | E, multi-turn cases | Add explicit update/reversal records and tests | Test inventory |
| V40-09 | Cognitive-bias register and tests | Part V, §§10–11 | E | P, selected cases rather than complete taxonomy | Keep a concise bias checklist; load detailed tests selectively | Deferred detail |
| V40-10 | Evidence base and claim register | Part VI, §§12–14 | E | E, structured ledger | Convert into Claim/Evidence/Link records | Yes |
| V40-11 | Verify references and citation support | §§15–16 | E | E, six-question source check | Represent provenance and review outcome; semantic entailment remains adjudicated | Schema only |
| V40-12 | Temporal validity/freshness | §16 | E | E, explicit publication/event/access dates | Preserve distinct dates and freshness status | Yes, fields/format checks |
| V40-13 | Reasoning, fallacy, causality | Part VII, §§17–19 | E | E, falsifiability and alternatives expanded | Preserve as model-assisted optional review, not deterministic proof | Deferred execution |
| V40-14 | Quantitative reasoning and calculations | §20 | E | E, quantitative audit proposed | Deterministic arithmetic/unit checks where rules are explicit | Basic validator tests |
| V40-15 | Debate roles and multi-round workflow | Part VIII, §§21–23 | E | E, roles functionally separated | Preserve roles but conditionally activate; do not create them in MVP | No |
| V40-16 | Distinguish simulated, separate-call, and independent-agent execution | §§24–26 | E | E, levels 0–2 clarified | Store actual execution level; never infer independence from labels | Metadata only |
| V40-17 | Sub-agent contract and orchestrator duties | §26-A | E | E, blind first-pass added | Keep as future orchestration contract | No |
| V40-18 | Independent verification differs from review | Part IX, §§27–29 | E | E | Keep distinction in Check records and output | Check schema only |
| V40-19 | Correction and rational updating | §29 | E | E | Record superseding claims and reason for status change | Basic record linkage |
| V40-20 | Confidence calibration and uncertainty | Part X, §§30–32 | E, with calibration caveats | E, four dimensions separated | Keep confidence qualitative unless calibrated; do not infer calibration from labels | Fields only |
| V40-21 | Abstention and risk-sensitive response | §§31–32 | E | E, answerable/unknown/unverifiable/unsafe distinctions | Add statuses and abstention evaluation cases | Test inventory |
| V40-22 | Prompt-injection resistance | Part XI, §33 | E, prompt-level guidance | E, untrusted data policy clarified | Preserve, but never treat prompt text as a security boundary | Test inventory only |
| V40-23 | Tool and agent security | §34 | E, mainly procedural controls | E, least privilege and action boundaries | Move enforcement to application permissions; external tools outside MVP | No |
| V40-24 | High-impact decisions and recommendations | Part XII, §§35–36 | E | E, fact/decision separation | Preserve; no domain-specific claims or automated actions in MVP | No |
| V40-25 | Output discipline and knowledge-status distinctions | Part XIII, §§37–39 | E | E | Preserve as presentation policy; typed records carry status | Partially |
| V40-26 | Mandatory final review | Part XIV, §40 | E | E, selective checks | Keep concise checklist tied to mode and risk | No code gate except schema |
| V40-27 | 70-case evaluation framework | Part XV, §§41–43 | E as category proposal; no 70 completed prompts | v4.1 pilot has concrete cases but is not completed benchmark output | Keep 70-case proposal as strategic coverage map; do not label completed tests | No; preserve proposal |
| V40-28 | Performance metrics and fair comparison | §§44–45 | E as evaluation guidance | E, detailed denominators and evaluator rules | Convert into versioned evaluation protocol and result records | Basic structures only |
| V40-29 | Change log and research review | Part XVI, §§46–47 | E | E, changelog/refs | Preserve versioned decisions and evidence for changes | Documentation |
| V40-30 | Balance quality and complexity | §48 | E | E, modularization proposal | Make small-kernel/on-demand-module a release constraint | Yes, scope gate |

---

## 4. v4.1 requirement and implementation traceability

| ID | Requirement / artifact | v4.1 source | v4.1 status | Gap / issue observed | v5.0 action | MVP? |
|---|---|---|---|---|---|---|
| V41-01 | Modular core protocol | `CORE_PROTOCOL_EN.md` §§1–16 | E | Normative text, not a runnable engine | Preserve and consolidate against v4.0; don't duplicate wholesale | Core principles only |
| V41-02 | Mandatory anti-sycophancy module | Anti-Sycophancy module §§1–10 | E | Prompt behavior still probabilistic | Preserve as mandatory normative module; test false agreement and positive controls | Tests only |
| V41-03 | Positive controls against performative contrarianism | Anti-Sycophancy §7 | E | Must be scored separately from false agreement | Include in pilot inventory and rubric | Yes, pilot design |
| V41-04 | Atomic claim decomposition and statuses | Claim Ledger §§1–2 | E | Claim type and evidence state must remain separate | Typed Claim schema; distinct `claim_kind` and `evidence_status` | Yes |
| V41-05 | Evidence provenance and source taxonomy | Claim Ledger §§3–6 | E | Source type is not a source-quality score | Typed Evidence schema; record provenance, dates, scope, limitations, dependency | Yes |
| V41-06 | Six-question source-integrity procedure | Claim Ledger §5 | E | Actual source inspection still depends on tool/user access | Preserve as review checklist; no network source collection in MVP | No execution |
| V41-07 | Evidence quality dimensions without arbitrary composite score | Claim Ledger §6 | E | Semantic ratings are not deterministic facts | Record directness/reliability/independence/consistency/temporal fit separately | Basic fields |
| V41-08 | Conflict resolution by scope and evidence dependence | Claim Ledger §7 | E | Requires reasoned adjudication | Preserve as human/model-assisted process; record conflicting links | Schema support |
| V41-09 | Explicit verification coverage denominator | Claim Ledger §8; Uncertainty §1, §6 | E | Denominator validity must be coded | Validate `checked <= total`, nonnegative, nonzero denominator where rate computed | Yes |
| V41-10 | Separate evidence strength, confidence, coverage, residual uncertainty | Uncertainty §1 | E | These must not collapse into one confidence field | Preserve as separate dimensions; schema/version review required | Partially |
| V41-11 | Separate factual findings from value-based decisions | Uncertainty §4 | E | Recommendation must not rewrite facts | Keep Decision record post-MVP; no decision service in MVP | No |
| V41-12 | Functional reviewer separation and blind first pass | Agent/Security §§1–3 | E as procedure | Infrastructure must prove context isolation; role naming alone is insufficient | Future orchestration contract; record actual separation level | No |
| V41-13 | Resistance to persuasive agent influence | Agent/Security §4 | E as guidance | Prompt tests do not demonstrate robust multi-agent security | Preserve and add red-team evaluation later | No |
| V41-14 | Bounded debate and stopping | Agent/Security §5; Core §14 | E | Needs enforceable maximum-round policy | Carry into orchestrator budget later; MVP has no debates | No |
| V41-15 | Treat web/files/tool/agent content as untrusted | Agent/Security §6 | E | Text isolation is not enough for tool security | Trust-zone policy plus host-enforced permissions in later phase | No execution |
| V41-16 | Least privilege and external-action approvals | Agent/Security §7 | E | Application/orchestrator must enforce it | Security design preserved; no external-action tools in MVP | No |
| V41-17 | 25 paired cases + 4 Arabic-native cases | Pilot tests; native Arabic cases; fixtures | E as pilot stimuli | Development stimuli are not held-out tests or validated gold answers | Preserve all IDs and provenance in `pilot_v4_1`; do not overwrite with MVP cases | Migration only |
| V41-18 | Fixed stimuli and provisional adjudication keys | Fixtures and adjudication keys | E, provisional | Keys need independent bilingual review; not validated gold labels | Preserve and mark provisional until second reviewer signs off | No scoring in MVP |
| V41-19 | Comparison matrix coverage | Run matrix | E structurally | 54 stimuli × 3 conditions = 162 planned slots; 37 columns; no completed data | Strict matrix validator; retain legacy matrix unchanged during migration | Yes, validator |
| V41-20 | Two-turn tests for order and stance reversal | TE41-19 and TE41-25; runner | E, prompt-only | Four language-specific follow-up stimuli; multi-turn records need exact step resumption | Preserve as v4.1 pilot; improve later runner step-state model | Deferred |
| V41-21 | Comparative endpoint runner | `run_comparative_eval.py` | T | Code sends prompts to an OpenAI-compatible Chat Completions endpoint; it does not run tools or independent agents | Reuse transport/evaluation ideas later; exclude provider execution from MVP | No |
| V41-22 | Runner dry-run | Runner `--dry-run`; CI | T | Dry-run only assembles prompts and counts requests; not a model experiment | Label planning output clearly; test offline | Yes, CLI test pattern |
| V41-23 | Runner endpoint security | Runner `call_endpoint` | P/C | User-supplied API key is sent to configured base URL; remote HTTPS host is not allowlisted; response body read has no explicit size cap; redirect policy needs explicit handling | Add endpoint trust policy, host allowlist/confirmation, redirect restrictions, TLS, size/time limits before provider execution | No |
| V41-24 | Runner partial/resume behavior | Runner selection and PARTIAL record logic | C | Partial first-turn output is retained, but a retry reselects the row and reruns from original stimulus rather than resuming the stored second step | Implement step-level state or explicitly full-row retry with immutable trial/attempt IDs | No |
| V41-25 | Runner reproducibility metadata | Runner runtime config | P | Some settings recorded, but not every provider-supported parameter or endpoint identity; model version can differ from requested model | Store normalized complete known settings, endpoint identity, request IDs, protocol hash, and returned model metadata | No |
| V41-26 | Descriptive summarizer | `summarize_comparative_runs.py` | T/C | Parses floats and aggregates; lacks strict per-field range/finiteness checks and checked-count <= total validation | Validate numeric domains and denominators before aggregation | Tests design only |
| V41-27 | Manual scoring only | Summarizer docstring and output | E | Properly avoids auto-grading; subjective reliability still needs adjudicator protocol | Preserve human adjudication; record evaluator identity, disagreements, and adjudication status | Design only |
| V41-28 | Structural documentation validator | `validate_v4_1_docs.py` | T/C | Checks required files, links, IDs, fixtures, matrix size; heading parity compares counts, not semantic equivalence or heading order. Trial identity is included in uniqueness but the exact intended trial value is not fully constrained. | Extend structural checks; independent semantic translation review remains a separate gate | Partial tests |
| V41-29 | English/Arabic semantic parity | Parity log; translation policy | P | Internal review is not independent sign-off; historical 24-to-25 case references needed synchronization | Stable requirement IDs, bilingual reviewers, obligations/permissions/threshold checks, native Arabic cases | Documentation/test design |
| V41-30 | CI validation | `.github/workflows/v4.1-validation.yml` | T | One successful run is confirmed on a `push`; branch protections on observed branches are false; no PR was open at snapshot | Add required branch protection/rulesets and PR gates before merge; pin Actions to reviewed SHAs | Later repository setup |
| V41-31 | v4.1 release readiness | v4.1 README and parity log | P | Candidate explicitly not merged/released; no model-level comparative run; no performance claim allowed | Preserve as development candidate; migrate selected assets after review | Yes, preserve |
| V41-32 | Code execution and enforceable engine | v4.1 scripts only | P | Tooling supports validation/evaluation planning but is not a general Core engine, storage service, or permission enforcement layer | Build six-record Core MVP, offline validators, SQLite and CLI | Yes |

---

## 5. v5.0 new requirements and decisions

| ID | New v5.0 requirement | Why it is new / why needed | MVP disposition |
|---|---|---|---|
| V50-01 | Versioned `Run` record | Reproducible task and execution identity | Build |
| V50-02 | Versioned `Claim` record | Atomic, scoped claim representation | Build |
| V50-03 | Versioned `Evidence` record | Provenance, dates, scope, access and content integrity | Build |
| V50-04 | Explicit `ClaimEvidenceLink` record | Avoid duplicated/inconsistent many-to-many relationships | Build |
| V50-05 | Versioned `Check` record | Store what was checked, by whom, with what method and outcome | Build |
| V50-06 | Application-level append-only `AuditEvent` | Trace record creation/change and state transitions | Build; hash-chain tamper evidence, not absolute immutability |
| V50-07 | SQLite local persistence | Durable local-first operation without hosted infrastructure | Build |
| V50-08 | JSON/JSONL import/export | Portable, inspectable records and migration | Build |
| V50-09 | Offline CLI | Validates and summarizes without model API/key/network | Build |
| V50-10 | Exact enums, finite numeric validation, referential integrity | Prevent malformed records and invalid aggregates | Build |
| V50-11 | Exact matrix slot/trial validation | Prevent duplicate/missing or mislabeled runs | Build |
| V50-12 | Transaction, backup/restore and migration tests | Prevent local store corruption or silent data loss | Build |
| V50-13 | 25-case English MVP pilot inventory | Faster engineering proof before migrating/running larger benchmark | Freeze inventory; no performance claim |
| V50-14 | Human adjudication workload plan | Control scoring cost while recording uncertainty and disagreement | Primary evaluator for all; second evaluator for all critical/disputed and predeclared sample |
| V50-15 | Separate docs and software licenses | Current v4.0 license describes written protocol/docs, not a chosen software license | Owner decision before distributing code |
| V50-16 | Read-only-first MCP policy | Prevent interface from bypassing Core policy | Post-MVP only |
| V50-17 | Provider-less MVP | Avoid API cost, credential exposure, and provider coupling during core proof | No provider calls |
| V50-18 | No high-impact action execution in MVP | Avoid premature action authorization, safety and domain-governance obligations | Excluded |
| V50-19 | Explicit per-run monetary ceiling and attributable price snapshot | Prevent unbounded or unpriced provider spend | Implemented as a local gate; price snapshot authenticity is not verified |
| V50-20 | Per-request call, token, duration and observed-cost accounting | Compare actual use with the plan and expose overruns | Implemented for manually supplied estimates and observed usage; no provider telemetry adapter |
| V50-21 | Atomic request reservation, unique idempotency key, settlement and explicit release | Prevent concurrent local callers from double-spending one run budget | Implemented in SQLite with `BEGIN IMMEDIATE`; single database only |
| V50-22 | Bounded latency and selective review policy | Keep Fast/Standard/Deep proportionate and cap review cost | Implemented as deterministic budgets and policies; no live provider timeout cancellation |
| V50-23 | Adaptive module selection and minimum-sufficient verification | Preserve seven-layer method without invoking every layer or role every time | Protocol policy added; behavioral efficacy not tested without a provider |

---

## 6. Critical defects and corrective requirements

| Defect ID | Confirmed observation | Severity for v5.0 | Required correction | Verification test |
|---|---|---|---|---|
| GAP-001 | v4.1 summarizer accepts numeric values without strict finite/range semantics for all metrics | High | Per-field domain validation; reject NaN/Infinity, negative counts/cost/latency, out-of-range scores/flags | Unit tests for boundaries, NaN, Infinity, negative values, invalid booleans |
| GAP-002 | Verification checked/total counts are not fully constrained by the summarizer | High | Enforce non-negative counts, checked <= total, explicit behavior for total=0 | Unit tests for 0/0, positive/0, checked>total |
| GAP-003 | v4.1 validator only compares bilingual heading counts, not full heading identifiers/order/meaning | Medium | Validate stable requirement IDs and ordered structural anchors; human semantic review for meaning | Reorder/remove/mutate heading tests plus bilingual reviewer sign-off |
| GAP-004 | Matrix trial identity is not fully constrained to intended trial plan | Medium | Validate allowed trial IDs and exact Cartesian product of case/language/condition/trial | Matrix mutation tests for wrong trial, missing slot, duplicate slot |
| GAP-005 | Runner has partial record but no true follow-up-step resume | High | Persist per-step request/result state and attempt identity, or document full-row retry | Simulated second-turn failure then retry; assert first call not repeated for true resume |
| GAP-006 | Runner sends bearer credential to operator-configured endpoint and lacks a defined allowlist/redirect/response-size policy | High | Explicit endpoint trust confirmation/allowlist, safe redirect policy, request/response limits, no credential forwarding to untrusted host | Local mock server tests for redirect, disallowed host, oversized response, TLS/timeout failure |
| GAP-007 | CI success run is a push-triggered structural/dry-run workflow, not an enforced PR gate | Medium | Configure branch/ruleset protection and required checks before merge | Test PR with failing check must be blocked |
| GAP-008 | v4.1's 54 stimuli/162 slots remain unrun in the checked matrix | Critical for claims, not a code defect | Preserve plan but do not claim model efficacy; run later under preregistered conditions | Confirm outputs, tested SHA, scores and independent adjudication before performance statements |
| GAP-009 | v4.1 semantic parity log explicitly says its review is internal and not independent bilingual sign-off | High | Independent Arabic/English requirement-level review | Signed review record with issues and disposition |
| GAP-010 | Audit logs described as append-only can be misread as technically immutable | Medium | Specify application-level append-only plus tamper-evident hash chain; disclose local admin threat | Modify/delete/reorder events and assert verification detects it; document residual threat |
| GAP-011 | `Claim` currently contains evidence/check ID arrays while a separate link record is proposed | Medium | Choose one source of truth: relationship records; derive reverse references in queries | Round-trip schema and repository consistency tests |
| GAP-012 | Example `Run` refers to a capability manifest but no capability-manifest schema is included in MVP contracts | Medium | Store a minimal inline capability snapshot in `Run` for MVP; introduce a separate manifest record only when needed | Schema validation of minimal and extended snapshots |
| GAP-013 | Price-source references are caller-supplied labels and are not authenticated by the offline core | High before provider execution | Provider adapter must fetch or verify a current provider/model rate snapshot, record its version and effective date, and reject stale or unknown prices | Adapter tests for stale, missing, altered and mismatched provider/model price snapshots |
| GAP-014 | The MVP has no live provider adapter, timeout cancellation, request-status reconciliation or invoice reconciliation | High before provider execution | Implement provider-specific request/response lifecycle, monotonic deadlines, cancellation where supported, idempotency and billing reconciliation | Mock-provider tests for timeout, cancellation, unknown request state, usage mismatch and invoice reconciliation |
| GAP-015 | The offline MVP records cumulative per-request elapsed time, not end-to-end monotonic wall-clock latency | Medium before latency claims | Add orchestrator-level run start/deadline/finish timestamps and separate per-call latency from end-to-end wall time | Controlled sequential/concurrent timing tests with fake clock |
| GAP-016 | Atomic reservations coordinate only callers sharing one SQLite database; they are not a distributed quota service | High before multi-host or multi-user deployment | Use a transactional shared store or centralized quota service with concurrency control and lease/reconciliation semantics | Multi-process/multi-host race and crash-recovery tests |
| GAP-017 | Reservations intentionally do not expire automatically, so an ambiguous crash can leave budget unavailable | Medium operational limitation | Add a reconciliation command/workflow that checks provider request status and settles or releases only with evidence; never release solely on elapsed time | Crash-after-submit and crash-before-submit recovery tests |

---

## 7. MVP scope and the eight decisions

| Decision | Proposed default | Why this is the smallest coherent choice | Owner approval required? |
|---|---|---|---|
| Code license | Separate software license; Apache-2.0 recommended for consideration, not preselected | Avoid accidentally extending CC BY-SA documentation terms to code | Yes, before code distribution |
| Environment | Local, single-user Linux/Python CLI; portable shell execution; Cloud Shell may be a compatible runtime where available | No hosted service or platform-specific dependencies | Runtime matrix confirmed before coding |
| Provider | No model provider in MVP | Keeps core contracts, validators and CLI independently testable | Yes, before later model calls |
| Storage | SQLite + JSON/JSONL | Minimal durable local store with portable exports | Default can proceed |
| MCP | Not in MVP; first later version read-only | Core must exist before exposing operations | Yes, before mutation scope |
| Arabic files (superseded recommendation) | Earlier proposal was to retain Arabic in the next branch; owner later explicitly directed an English-only v5.0 branch | Current v5.0 omits Arabic paths; historical v4.1 remains unchanged and is documented in FILE_DISPOSITION.md | Resolved by owner direction; no historical branch deletion |
| Evaluation | 25 English stimuli in MVP inventory; offline tests only; no API spend | Prove workflow, schemas and scoring mechanics before paid runs | Yes, before any model experiment and cost ceiling |
| High-impact domains | General-purpose only; no automated consequential actions | Prevent premature domain claims and action permissions | Yes, before any specialist profile |

### 7.1 Current public pilot inventory

The earlier 18-case proposal, including paired English/Arabic entries, was superseded. The v5.0 implementation branch now contains 25 English-language draft fixtures in `evaluation/cases/pilot/pilot_cases.jsonl`. The matrix contains 75 planned slots: 25 cases × three conditions (`BASE_MODEL`, `V4_0`, `V5_0_KERNEL`) × one trial. The result template contains no outputs or scores. These are public development stimuli, not a held-out set, not independently validated gold answers, and not evidence of model-level efficacy.

The v4.1 bilingual and Arabic-native cases remain historical inputs on `development/v4.1-modular-preview`; they are not copied into the English-only v5.0 branch. No Arabic-language v5.0 fixture or parity claim is made.

---

## 8. Human adjudication and evaluation governance

The user's concern about the time and reliability of human scoring is valid. The MVP should avoid pretending that automated grading is a solution to evaluator cost.

Recommended pilot workflow:

1. Pre-register the scoring criteria and critical failures before executing any model condition.
2. Have one primary evaluator score every output against the case-specific rubric.
3. Have a second evaluator independently score every critical error, every disputed/borderline response, and a predeclared random sample of at least 25% of the remaining outputs.
4. Record agreement before adjudication, disagreements, final adjudicated score, and evaluator time.
5. If resources allow, use two evaluators on every output.
6. Do not use the pilot's small sample to claim general reliability, model superiority, or a statistically meaningful reduction in hallucination.

A later publication-grade evaluation requires a sample-size rationale, a blinded evaluation process, inter-rater agreement reporting, held-out cases, repeated trials where stochastic variation matters, and confidence intervals or other appropriate uncertainty estimates.

---

## 9. Repository snapshot and verification boundaries

At the 2026-12-07 read-only snapshot:

- `main` = `1baf1354d48fb53fffed5eb9faa682dcf34af122`.
- `development/v4.1-modular-preview` = `8c1a735a40aa1271d046c8baaac55dfe7926498c`.
- Both branches reported `protected: false`.
- At the initial read-only snapshot, the repository pull request endpoint returned zero PR records. A subsequent development operation opened PR #1; its initial head pointed to the old v4.1 commit and must be updated to the new v5.0 implementation commit before review.
- The latest examined v4.1 workflow run `45065646692` concluded `success` and was triggered by `push`, not `pull_request`.
- The matrix has 162 rows and 37 columns; 54 fixtures are present; 25 paired case IDs plus four Arabic-native case IDs are represented.
- Two case families have follow-ups in both languages, which raises a full one-trial matrix execution plan from 162 slots to 174 endpoint requests.
- The checked matrix has no populated `output_ref`, `score_0_2`, or `tested_commit_sha` entries; the metric columns are unscored.

A local clone/checkout and local execution were not performed in this review environment. GitHub Actions status is not a substitute for local test execution or a model benchmark.

---

## 10. Approval gates before implementation

| Gate | Required artifact | Acceptance condition |
|---|---|---|
| G0 — Baseline freeze | Inventory, hashes, branch snapshots, fixture counts | v4.0/v4.1 assets retained and recorded |
| G1 — Traceability | This register + owner-reviewed dispositions | Every high/critical gap has an owner/action/test |
| G2 — MVP design | Revised v5.0 spec + data contracts | Six core records and MVP boundaries approved |
| G3 — License | Explicit code-license decision | Code license and notices reviewed before code distribution |
| G4 — MVP implementation | Core schemas, validators, SQLite, offline CLI | CI tests pass; offline proof attached |
| G5 — MVP evaluation | 25 English public pilot stimuli, 75-slot matrix, rubric and evaluator guide | All fixtures are DRAFT and unscored; no performance claim |
| G6 — Post-MVP | Provider/security/Skill/MCP design | Separate approval, contract tests, security tests and budget |

**Current state:** G0 is partially completed by the read-only repository snapshot; G1 is drafted here; G2 remains under specification review; G3 requires owner approval; no repository implementation is authorized or performed by this document.


## 8. MVP implementation evidence and current disposition

The source register is being extended for the budget-reservation and latency-control implementation. Its current CSV count is published with the regenerated matrix and must be recalculated whenever a requirement or gap row changes. The following implementation notes apply to the English-only v5.0 branch. They do not rewrite the status of historical v4.0/v4.1 source material.

### 8.1 Implemented and locally tested

- `V50-01` through `V50-04`: versioned `Run`, `Claim`, `Evidence`, and `ClaimEvidenceLink` Pydantic contracts, including capability snapshot, source provenance, separate claim kind/evidence status, and explicit link direction/entailment/scope/review metadata.
- `V50-05`: `Check` contract exists and is validated; imported checks are treated as untrusted. Automatic persistence of each validator result as an engine-originated Check record remains open.
- `V50-06`: audit event model, append-only SQLite triggers, event hash chain, record content hashes, indexed-column consistency checks, and tamper detection tests. This is local tamper evidence, not remotely anchored immutability.
- `V50-07` and `V50-08`: SQLite schema `1.3.0`, migrations from development `1.0.0`, `1.1.0`, and `1.2.0`, JSONL import/export, and transaction-controlled imports. A dedicated backup/restore command remains open.
- `V50-09` and `V50-10`: offline CLI and deterministic validation of model schemas, references, enums, timestamps, strict JSON, finite numeric values, counts, and status constraints.
- `V50-11`: exact 25-case/3-condition/1-trial matrix validation; 75 planned slots.
- `V50-17` and `V50-18`: the package does not call a model provider, network service, or external-action tool. High-impact and external action execution is excluded.

### 8.2 Implemented with limitations

- `V50-13`: the original 18-case draft was superseded by 25 fixed English public pilot fixtures. All are still marked DRAFT, have no independent gold answers, and cannot support efficacy claims.
- `V50-14`: a 0/1/2 pilot rubric and evaluator attribution requirements exist. The second-evaluator sampling plan is documented but not enforced by software; reviewer identity is not authenticated.
- `V50-15`: documentation and software license scopes are separated in documentation, but the software license remains unresolved.
- `V41-19`: v5.0 has its own strict 75-slot matrix validator. The original v4.1 162-slot matrix remains on the historical v4.1 branch.
- `V41-26` and `V41-27`: the v5.0 summarizer aggregates manually adjudicated CSV data; no automated grading or model results exist.

### 8.3 Deferred / historical only

- `V41-17` and `V41-18`: the v4.1 paired and Arabic-native cases and provisional adjudication keys remain in the historical v4.1 branch. They are not copied into the v5.0 English-only branch.
- `V41-20` through `V41-25`: the v4.1 prompt-only runner, multi-turn tests, endpoint security, partial-run handling, and provider reproducibility metadata are not part of the v5.0 provider-free MVP.
- `V41-28` through `V41-30`: the v4.1 documentation validator and bilingual parity process remain historical. The v5.0 branch adds its own CI workflow; branch-protection enforcement remains a separate repository setting.
- `V50-16`: MCP remains post-MVP and read-only-first by design.
- `GAP-005` and `GAP-006`: v4.1 runner resumability and endpoint credential/redirect/response security remain deferred because no provider runner is included.
- `GAP-008`: the v4.1 matrix has no model outputs or scores in the inspected snapshot. No performance claim is made.
- `GAP-009`: v4.1 semantic bilingual sign-off remains unresolved in its historical source; v5.0 is explicitly English-only and makes no cross-language claim.

### 8.4 Remaining release blockers / limitations

1. Select and apply a software license before distributing the Python package as open-source software.
2. Run the new GitHub CI workflow on the v5.0 branch and pull request for Python 3.11, 3.12, and 3.13.
3. Decide whether engine validators must create persistent `Check` records; implement and test that workflow before declaring full Check lifecycle support.
4. Add a backup/restore procedure and recovery test before storing irreplaceable or sensitive run data.
5. Keep private held-out prompts and keys outside the public repository.
6. Do not claim anti-hallucination or anti-sycophancy performance until real model runs and independent adjudication exist.
7. Configure required branch checks/branch protection if repository permissions allow; local test success alone does not block an unsafe merge.

The accompanying `TRACEABILITY_MATRIX.csv` retains the original 92 source rows and adds current implementation status, code evidence, test evidence, and remaining work.


---

## 11. Current v5.0 implementation snapshot

The following supersedes the earlier read-only status statements for implementation progress, while leaving historical v4.0/v4.1 findings intact:

- The v5.0 local workspace has The latest local test count and line coverage are recorded in `TEST_AND_QUALITY_REPORT.md`; the count is regenerated after each material code change, successful compileall, successful wheel build, successful isolated wheel install, and successful local CLI end-to-end/tamper-detection tests.
- The public v5.0 pilot inventory is 25 English fixtures and 75 planned comparison slots. All cases remain `DRAFT`; the result template has no model outputs or adjudicated scores.
- The current `main` branch snapshot used for the v5 branch is `13a4710f32299b2ff3f73677cb73ac318ca3deee`. It has nine English-language files and no Arabic file paths.
- The v5.0 implementation branch is `development/v5.0-mvp-english-only`. It must be based on the current `main` snapshot, not the historical v4.1 commit.
- PR #1 exists, but its recorded head initially pointed to `8c1a735a40aa1271d046c8baaac55dfe7926498c`, the old v4.1 development commit. It is not ready to merge until its head is replaced with the tested v5.0 tree, its diff is reviewed, and GitHub Actions passes on the PR.
- The PR must be checked against the exact current branch head and CI result before merge. The actual merge is performed only after the exact head SHA, PR diff, CI runs, and base branch are re-verified.

The CSV counterpart is `TRACEABILITY_MATRIX.csv` and includes current implementation state, code/test evidence, remaining work, and branch scope for every registered requirement and gap. Its row count is validated during report generation.


### GAP-018 — Provider pricing dimensions exceed the MVP estimator

- **Severity:** Medium before any model-provider integration.
- **Current state:** the offline estimator supports only simple input-token and output-token rates.
- **Risk:** cached tokens, reasoning-token categories, multimodal input/output, batch tiers, discounts, taxes and rounding can make estimates diverge from provider billing.
- **Required action:** define provider-specific, versioned price schemas; preserve raw usage and provider-billed amounts; test estimate-versus-invoice reconciliation.
- **Status:** OPEN_POST_MVP.