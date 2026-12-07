# TRUTH ENGINE v5.0 MVP

**Project status:** MVP implementation candidate; not a stable release. This package is an offline-first evidence-record and validation utility. It is not an autonomous truth detector and does not establish real-world truth merely because a record passes validation.

## Scope

The first implementation deliberately focuses on a small, locally executable core:

- Versioned Pydantic contracts for runs, claims, evidence, claim/evidence links, checks, audit events, evaluation cases, matrices, and results.
- Deterministic validation of JSONL records, evaluation matrices, score ranges, flags, numeric values, and verification-count relationships.
- Local single-user SQLite persistence with foreign keys, transactional batch import, a state-transition table, and a hash-chained audit log.
- An offline command-line interface for database initialization, import/export, record inspection, schema export, matrix validation, audit verification, evaluation summaries, advisory budget checks, atomic request reservations, reservation settlement/release, and audited usage reporting.
- Deterministic FAST/STANDARD/DEEP workload ceilings for model calls, review rounds, tokens, per-call timeout, total wall time, retries, and parallel independent reviewers.
- A capability-aware cost gate that requires a per-run ceiling and attributable price snapshot, reserves headroom atomically before a request, and reconciles actual usage afterward.
- A 25-case English-language public pilot inventory and a 75-slot comparison plan. The cases are draft evaluation stimuli, not a validated gold benchmark and not model-performance evidence.

The MVP does not include model-provider calls, web search, autonomous agents, Skill packaging, MCP, HTTP APIs, plugins, a web UI, or write-capable external actions. The budget lifecycle is implemented and tested, but it is not connected to a provider adapter: it reserves local budget, records externally supplied usage, and does not send, cancel, or independently reconcile provider requests.

## Requirements

- Python 3.11 or newer.
- Pydantic 2.x.
- pytest 8.x or 9.x for development tests.

No model API key, hosted database, payment method, internet connection, or external service is required for the offline MVP workflows.

## Install locally

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

## Quick start

Initialize a database:

```bash
truth-engine init --db .truth-engine/truth-engine.sqlite3
```

Create an offline run record:

```bash
truth-engine run create \
  --task-type RESEARCH \
  --language en \
  --risk LOW \
  --mode AUTO \
  --max-cost-usd 0.02 \
  --db .truth-engine/truth-engine.sqlite3
```

Validate the public pilot cases:

```bash
truth-engine validate \
  --kind evaluation-case \
  --input evaluation/cases/pilot/pilot_cases.jsonl
```

Import them transactionally:

```bash
truth-engine import-jsonl \
  --kind evaluation-case \
  --input evaluation/cases/pilot/pilot_cases.jsonl \
  --db .truth-engine/truth-engine.sqlite3
```

Export JSON Schemas:

```bash
truth-engine schemas export --output-dir build/schemas
```

Check a proposed model request (diagnostic only; this does not authorize sending it):

```bash
truth-engine budget check \
  --run-id RUN_ID \
  --estimated-input-tokens 1200 \
  --reserved-output-tokens 500 \
  --estimated-cost-usd 0.004 \
  --pricing-source "provider-price-snapshot:2026-12-07" \
  --estimated-duration-seconds 8 \
  --db .truth-engine/truth-engine.sqlite3
```

A future provider adapter MUST use the atomic reservation command before sending a request. A successful `budget check` is advisory and MUST NOT be treated as permission to send:

```bash
truth-engine budget reserve \
  --run-id RUN_ID \
  --request-key "RUN_ID-primary-01" \
  --estimated-input-tokens 1200 \
  --reserved-output-tokens 500 \
  --estimated-cost-usd 0.004 \
  --pricing-source "provider-price-snapshot:2026-12-07" \
  --estimated-duration-seconds 8 \
  --reason "Reserve primary request budget" \
  --db .truth-engine/truth-engine.sqlite3
```

After the external provider request has actually completed, settle the returned reservation using provider-reported usage:

```bash
truth-engine budget record \
  --reservation-id RESERVATION_ID \
  --input-tokens 1180 \
  --output-tokens 420 \
  --cost-usd 0.0038 \
  --elapsed-seconds 7.4 \
  --reason "Provider usage receipt" \
  --db .truth-engine/truth-engine.sqlite3
```

Release a reservation only when it is confirmed that the provider request was never submitted and incurred no charge:

```bash
truth-engine budget release \
  --reservation-id RESERVATION_ID \
  --not-started-confirmed \
  --reason "Transport failed before request submission" \
  --db .truth-engine/truth-engine.sqlite3
```

`budget report` shows actual usage, active reservations and remaining headroom. Reservations are not automatically expired: an ambiguous request remains reserved until its outcome is reconciled. A request key is unique within a run and serves as a local idempotency key; a new retry requires a new key and consumes the retry/model-call budget.

All primary requests, counter-checks, independent reviewer requests and retries consume the same mode-specific call/token/time/cost ceilings. The DEEP profile allows at most five total requests: the primary request plus a combined maximum of four review requests and one optional retry, competing for the same remaining slots. Parallel reviewers are disabled by default in every mode; DEEP may explicitly allow at most two only when truly separate contexts and distinct reviewer instances are available.

The budget helper currently prices only simple input/output token rates. Cached tokens, reasoning-token classes, multimodal billing, batch tiers, discounts and taxes need provider-specific pricing schemas. The recorded duration sum is not a true end-to-end monotonic deadline or cancellation guarantee.

An unset `--max-cost-usd` blocks request reservation. Use `--max-cost-usd 0` only when a free tier is explicitly confirmed and referenced. The local core validates that a price-source reference exists, but it cannot authenticate provider pricing or independently verify invoices.

Verify the local audit chain:

```bash
truth-engine audit verify --db .truth-engine/truth-engine.sqlite3
```

Validate that the pilot comparison matrix contains every case/language/condition/trial combination:

```bash
truth-engine matrix validate \
  --input evaluation/matrices/pilot_matrix.csv \
  --expected-cases-file evaluation/cases/pilot/pilot_cases.jsonl \
  --expected-condition BASE_MODEL \
  --expected-condition V4_0 \
  --expected-condition V5_0_KERNEL \
  --expected-trial 1
```

Summarize manually adjudicated results (the provided template is intentionally unscored):

```bash
truth-engine evaluate summarize \
  --input evaluation/results/pilot_results_template.csv \
  --output build/pilot_summary.csv
```

Run tests:

```bash
python -m pytest
```

If the package is not installed, run tests from the repository root; pytest is configured to add `src/` to the import path.

## Core record contracts

The six core workflow/audit records are:

1. `Run`: task scope, execution mode, capability snapshot, model metadata, and lifecycle state.
2. `Claim`: atomic proposition, scope, claim kind, evidence assessment, and separately described qualitative confidence.
3. `Evidence`: source provenance, locator, dates, access limitations, dependency group, authenticity and freshness assessments.
4. `ClaimEvidenceLink`: direction, entailment assessment, scope match, review method, reviewer, and rationale.
5. `Check`: a typed check result tied to a subject in the same run.
6. `AuditEvent`: append-only event metadata and a hash-chain link.

The budget reservation is a seventh operational lifecycle contract, separate from the six core records. It records a request-key-bound reservation and must transition only from `RESERVED` to `CONSUMED` or `RELEASED`.

Evaluation contracts are additional records required by the offline evaluation workflow: `EvaluationCase`, `EvaluationMatrix`, and `EvaluationResult`. The evaluation fixtures use typed evidence-packet items and require review attribution before a case can be marked reviewed or approved.

## Important integrity and security limits

- Deterministic validation proves only that a programmed structural or arithmetic condition passed. It does not prove that a factual claim is true.
- A `SUPPORTED` claim requires a `SUPPORTS` link whose entailment assessment is `FULL`, whose scope match is `MATCH`, and whose review is completed by a human reviewer or external expert. The adjudication is still a recorded review judgment, not an automatic fact oracle.
- Newly created runs must start in `CREATED`; lifecycle transitions use the transition API and produce audit events. Batch imports are dependency-ordered before insertion.
- Private held-out evaluation cases and non-public evidence are blocked from JSONL export unless the caller explicitly opts in.
- The CLI rejects database symlinks, avoids silently creating an uninitialized database for read operations, and validates complete matrix coverage when the expected dimensions are supplied.
- A hash-chained audit log is tamper-evident against ordinary accidental or partial modification. A local administrator who can replace the database and recompute the chain can still rewrite local history. This is not a remotely anchored or cryptographically signed audit service.
- SQLite is local and single-user. Database file permissions are restricted on POSIX systems, but SQLite is not encrypted by this package. Use operating-system full-disk encryption and do not store credentials, secrets, or unnecessary sensitive data in the database.
- Imports are validated before writes and persisted in one transaction. An invalid record prevents the batch from being partially imported.
- The CLI does not fetch URLs, execute shell commands from input, call a model provider, or perform external actions.
- The budget gate denies paid calls when the cost ceiling or pricing reference is absent. Advisory preflight decisions, reservation creation, settlement and release are recorded in the audit chain. SQLite uses `BEGIN IMMEDIATE` so concurrent local callers cannot reserve the same run headroom. This is single-user local coordination, not a distributed lock. Provider-reported usage is not independently verified in this MVP.

## Database compatibility

The SQLite schema has its own version, independent of the protocol version. The current schema version is `1.3.0`. The initialization routine supports development schemas `1.0.0`, `1.1.0`, and `1.2.0`; migration tests cover the new reservation table. Back up important database files before upgrading any development database. Unsupported future schema versions are rejected rather than guessed.

## License status

The existing root `LICENSE` covers the original written protocol and documentation under CC BY-SA 4.0. It does not expressly license the newly added Python code. A separate software license must be selected by the repository owner before the code is represented as an openly licensed software package. Until then, code-license status is unresolved; do not infer that the documentation license automatically covers source code.

## Language policy for this development branch

This branch intentionally removes Arabic-language files and uses English for repository documentation, code comments, schemas, and public pilot fixtures. This repository-language choice does not imply that future runtime inputs or outputs must be English-only; runtime language support must be separately specified and tested before being claimed.

## Evaluation status

`evaluation/matrices/pilot_matrix.csv` defines 75 planned slots: 25 public cases under `BASE_MODEL`, `V4_0` and `V5_0_KERNEL`, one trial each. The result template contains no outputs or scores. It is an execution plan, not a benchmark result. This offline MVP does not call a model provider; model-level A/B runs require a separately configured adapter and matched model settings.

## Project documentation

- [Adaptive verification policy](docs/protocol/ADAPTIVE_VERIFICATION_POLICY.md)

- [Architecture and implementation specification v0.8](docs/architecture/TRUTH_ENGINE_v5.0_ARCHITECTURE_IMPLEMENTATION_SPECIFICATION_v0.8.md)
- [Cost and latency policy](docs/protocol/COST_AND_LATENCY_POLICY.md)
- [Execution mode policy](docs/protocol/EXECUTION_MODE_POLICY.md)
- [Implementation status](docs/engineering/IMPLEMENTATION_STATUS.md)
- [Test and quality report](docs/engineering/TEST_AND_QUALITY_REPORT.md)
- [Requirement traceability and gap register](docs/engineering/TRACEABILITY_AND_GAP_REGISTER.md)
- [Implementation traceability matrix](docs/engineering/TRACEABILITY_MATRIX.csv)
- [Engineering critique and closure status](docs/engineering/DRAFT_ENGINEERING_CRITIQUE.md)
- [Input reference inventory](docs/engineering/INPUT_REFERENCE_INVENTORY.md)
- [English-only file disposition](docs/engineering/FILE_DISPOSITION.md)
- [Evaluation rubric v1.0](evaluation/RUBRIC_v1.0.md)

## Development status

This branch is an implementation candidate. Passing the offline test suite does not establish anti-hallucination, anti-sycophancy, security, cross-model compatibility, or benchmark improvement. Those claims require separate controlled model evaluations and security tests in the actual deployment environment.


## Software licensing note

The existing root `LICENSE` and `NOTICE.md` describe the original written protocol and documentation. The new Python source is not yet covered by a separately selected software license. Do not assume that CC BY-SA 4.0 automatically licenses the added code. The repository owner must resolve the code-license choice before the package is represented as an openly licensed software distribution.