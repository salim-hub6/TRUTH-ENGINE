# Changelog

## [5.0.0-mvp.2] — 2026-12-07

### Added

- Added atomic SQLite budget reservations for each planned provider request, including per-run idempotency keys, reserved token/cost/time headroom, settlement, explicit release and audit-chain coverage.
- Added a request capability gate: provider calls are denied unless the run declares `SINGLE` or `MULTIPLE` model-call capability and records a provider/model identity.
- Added an adaptive verification policy that keeps the seven-layer v4.0 map conceptual, loads specialist checks only when required, and avoids repetitive role-play and duplicate model calls.
- Added explicit cost and latency controls for FAST, STANDARD and DEEP, with parallel reviewers disabled by default and opt-in only under separate-context and budget constraints.
- Added schema migration from SQLite 1.2.0 to 1.3.0 and tests for migration preservation, reservation concurrency, duplicate request keys, settlement, release and reservation tampering.
- Modularized the architecture specification into five focused parts and an index; split CLI parser assembly from command execution to keep source files maintainable.
- Added adaptive verification policy and explicit cost/latency limits. Review rounds and retries share each mode's total call cap; parallel reviewers remain disabled by default. Documented remaining provider-pricing, wall-clock, cancellation, distributed-quota and invoice-reconciliation gaps.

### Corrected

- Made `budget check` explicitly advisory; it never authorizes sending a provider request.
- Changed duplicate reservation keys from unhandled exceptions to denied, audited decisions.
- Tightened request-key syntax to prevent whitespace and control characters.
- Clarified that local reservations are single-database coordination, not a distributed quota or provider billing guarantee.

### Limitations

- The MVP still does not execute provider requests, cancel in-flight calls, authenticate price snapshots, or reconcile provider invoices. No model outputs or adjudicated benchmark scores are present.
- Parallel review remains disabled by default; the MVP does not run actual reviewers.


All notable changes to TRUTH ENGINE are documented here.

A protocol version identifies a documented release; it does not imply independent scientific validation, uniform behavior across models, or proven performance improvement.

## [5.0.0-mvp.1] — 2026-12-07

### Added
- Added an offline-first Python package with versioned Pydantic contracts for runs, claims, evidence, claim/evidence relationships, checks, audit events, and evaluation records.
- Added SQLite schema versioning, transactional JSONL import/export, a local CLI, deterministic record/matrix validation, evaluation summaries, schema export, and audit verification.
- Added an English-only 25-case public pilot inventory, a 75-slot comparison matrix, and a predeclared 0/1/2 adjudication rubric.
- Added local test coverage, an end-to-end CLI workflow, tamper-detection checks, package build/install smoke tests, and GitHub Actions CI configuration.
- Added implementation status, quality report, requirement traceability, file-disposition, security, and architecture documentation.

### Changed
- Established the English-only v5.0 implementation branch by using the current English-only `main` snapshot as its base. Historical v4.1 bilingual source material remains on its separate branch and is not copied into v5.0.
- Replaced the original 18-case MVP proposal with 25 English public pilot fixtures and 75 planned comparison slots. The cases remain DRAFT and unscored.
- Reduced the initial implementation to an offline, single-user local package. Provider execution, network research, Skill, MCP, API, Plugin, web UI, and high-impact actions remain outside MVP.

### Limits
- Local verification is not a model benchmark. No model outputs or adjudicated scores are included.
- Automatic persistence of every validator result as an engine-originated Check, SQLite encryption, backup/restore tooling, authenticated evaluator identities, and remote audit anchoring remain unimplemented.
- The software license for newly added Python code remains unresolved; the existing root license notice describes the original written documentation and must not be assumed to license the new code.
- GitHub CI and PR status must pass before merge; local test success is not a substitute.

## [4.0.0] — 2026-11-13

## [4.0.0] — 2026-11-13

### First public edition and repository publication package

- Published the provider-neutral, capability-aware TRUTH ENGINE v4.0 protocol in English, with a parallel Arabic translation.
- Added bilingual project landing pages and installation guides.
- Added session-level quick-start prompts in English and Arabic. These are explicitly not replacements for the full protocol.
- Added illustrative usage scenarios and an evaluation guide with a reproducibility record template.
- Added a project attribution notice for the public name `salim-hub6` and an explicit CC BY-SA 4.0 license notice with links to the canonical summary and complete legal code.
- Clarified that the protocol defines a 50-case core and 20-case additional evaluation framework by category; the repository does not yet contain 70 individually finalized test prompts or benchmark results.
- Preserved the v4.0 protocol text and its 48 numbered sections; the documentation package does not claim that new deployment or evaluation performance has been experimentally demonstrated.

### Protocol capabilities documented in v4.0

- Added a compatibility and deployment guide for hosted models, open-weight models, assistants, agents, sub-agents, chat interfaces, APIs, and orchestration frameworks.
- Explicitly stated that uniform behavior and performance across all models are not guaranteed, while establishing cross-model portability as an ongoing project objective.
- Added capability discovery and distinct execution levels: single-model multi-perspective reasoning, multiple calls to one model, and actual multi-agent or multi-model execution.
- Preserved the seven-layer epistemic-integrity architecture.
- Added the Constructive Critical Partnership rule: do not flatter at the expense of truth and do not disagree merely for disagreement's sake.
- Expanded evidence discipline to include multimodal material and explicit claim-status distinctions.
- Preserved the three debate roles and structured debate rounds.
- Added a coordinator and sub-agent operating contract covering task scope, permissions, evidence, output requirements, verification, and stopping conditions.
- Strengthened tool security and human-approval controls for actions with external impact.
- Added cross-model and cross-platform evaluation guidance.
- Clarified that the release is experimental and makes no claim of proven performance improvement or universal compatibility.

### Validation status

- The protocol structure and publication files were checked for expected files, section numbering, required links, encoding, and unresolved placeholders before publication.
- No claim is made that v4.0 has been independently benchmarked across providers or model families.
- Compatibility and effectiveness must be evaluated per model, version, configuration, and tool environment.

### Earlier design history

Earlier project discussions and drafts explored anti-sycophancy, hallucination resistance, evidence verification, confidence calibration, rational updating, causal reasoning, multi-agent debate, groupthink, prompt-injection resistance, and the seven-layer architecture. v4.0 consolidates and extends those design principles into a provider-neutral public protocol. Earlier drafts should be treated as historical design material, not as independently validated releases.