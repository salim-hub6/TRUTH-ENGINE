# TRUTH ENGINE v5.0 MVP — Implementation Status

**Branch target:** `development/v5.0-mvp-english-only`  
**Status:** Implementation candidate; not a stable release.  
**Repository language:** English-only for this branch.  
**Evaluation status:** 25 public English case fixtures; 75 planned slots; no model outputs or scores.

## Implemented

- Pydantic v2 contracts for `Run`, `Claim`, `Evidence`, `ClaimEvidenceLink`, `Check`, `AuditEvent`, `EvaluationCase`, `EvaluationMatrix`, and `EvaluationResult`.
- Inline capability snapshots and consistency checks distinguishing available capability, call count, separate contexts, model/agent instances, and action permissions.
- Deterministic FAST / STANDARD / DEEP selection using explicit task metadata. FAST permits one model call and zero review rounds; STANDARD two calls and one targeted review round; DEEP up to five total calls. Up to four review requests and one retry are maxima that share this same five-call ceiling; they are not additive. The CLI rejects mode downgrades below the policy minimum.
- Mode-specific budgets for input/output/combined tokens, per-call timeout, total wall time, retries, and parallel reviewers. Budget reservation requires explicit cost ceiling, attributable provider/model price snapshot, declared model-call capability and a unique safe request key; duplicate keys are denied and audited.
- Budget CLI commands for advisory check, atomic reserve, reservation settlement, explicit release, and remaining-budget/overrun reports. All decisions and lifecycle events are written to the audit chain. Parallel reviewers are disabled by default.
- SQLite single-user storage with schema version `1.3.0`, migration paths from development schemas `1.0.0`, `1.1.0`, and `1.2.0`, foreign keys, transaction-controlled imports, and POSIX file-permission hardening.
- Strict JSONL parsing that rejects duplicate keys, non-standard NaN/Infinity constants, oversized input, malformed JSON, and invalid record shapes.
- Dependency-ordered batch import and provenance restrictions: imports cannot self-assert engine validation, completed human review, or adjudicated results.
- Evidence-link review and claim adjudication guards. A `SUPPORTED` claim requires a reviewed `SUPPORTS` link with `FULL` entailment and `MATCH` scope; local attestation is explicitly not identity authentication.
- Run lifecycle transition rules, append-only audit table triggers, event hash chaining, current-record content hashes, and audit verification.
- Offline CLI for init, validate, import/export, list/show, run create/transition, link review, claim adjudication, matrix validation, evaluation summary, schema export, and audit verification.
- 25 English-language public pilot cases, 75 matrix slots, and an unscored result template.
- Formula-injection-safe summary CSV export, symlink rejection for SQLite/summary outputs, and export gates for private cases/non-public evidence.
- GitHub Actions CI workflow for Python 3.11/3.12/3.13, tests, pilot validation, summary/schema smoke checks, wheel build, and isolated package import.

## Explicitly not implemented

- Automatic persistence of every validator result as an engine-originated `Check` record.
- Automatic claim extraction, source retrieval, semantic entailment judgement, or model output grading.
- Model-provider calls, web retrieval, independent-agent orchestration, Skill packaging, MCP, HTTP API, plugin, UI, network services, and external actions. The atomic reservation lifecycle is implemented locally and is ready to be called by a future provider adapter. No provider adapter exists; request cancellation, provider-side idempotency, price-snapshot authentication and billing reconciliation are not implemented.
- Encrypted SQLite storage, remote audit anchoring, multi-user isolation, private hold-out service, and a dedicated backup/restore command.
- Authenticated evaluator identities or a second-evaluator workflow enforced by software.

## File and language disposition

See [FILE_DISPOSITION.md](FILE_DISPOSITION.md). This branch is English-only; previous v4.x and uploaded Arabic references are not copied or modified.

## Verification record

See [TEST_AND_QUALITY_REPORT.md](TEST_AND_QUALITY_REPORT.md) for exact local versions, test count, coverage, compile, wheel build, isolated install, CLI end-to-end workflow, and tamper-detection result. The local results do not replace the GitHub CI run on this branch or pull request.

## Claims not made

Passing local tests does not demonstrate reduced hallucination or sycophancy, calibrated confidence, cross-model compatibility, source truthfulness, or security for networked/multi-user deployment. The pilot matrix is planned and unscored.

## Cost and latency limitations

- The offline mode selector uses explicit task metadata; it does not infer safety/risk reliably from arbitrary user prose.
- `budget check` is advisory only. `budget reserve` is the authoritative local reservation gate for a future provider adapter.
- All model requests, targeted reviews and retries share one mode call ceiling. DEEP allows at most five total calls, not one primary + four reviews + one retry in addition.
- Parallel reviewers are disabled by default. The MVP validates declarations and budget limits but does not execute parallel reviewers.
- Current cost estimation covers simple input/output token rates only. Cached/reasoning/multimodal/batch/tiered billing needs a provider-specific price model.
- Recorded elapsed time is cumulative per-call time, not a monotonic end-to-end deadline. Runtime cancellation, queueing and actual parallel latency remain unimplemented.
- Atomic budget reservations are local to one SQLite database. Multi-host quota control and automatic reconciliation of ambiguous provider requests remain future work.