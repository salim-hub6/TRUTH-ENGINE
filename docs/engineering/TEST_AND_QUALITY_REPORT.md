# TRUTH ENGINE v5.0 MVP — Test and Quality Report

**Run date:** 2026-12-07  
**Workspace:** local v5.0 implementation candidate  
**Status:** Local checks passed. GitHub push/PR CI has not yet been confirmed for the final implementation commit.

## Environment

| Component | Version |
|---|---|
| Python | 3.13.5 |
| Pydantic | 2.13.5 |
| pytest | 9.0.2 |
| pytest-cov | Installed in the execution environment |
| setuptools | 82.0.1 |

## Automated tests

**107 tests passed; 0 failures.**

Commands:

```bash
python -m pytest -q
python -m compileall -q src tests
python -m pytest --cov=truth_engine --cov-report=term-missing --cov-report=json:build/coverage-final.json -q
```

The measured coverage run reported 2,230 statements, 315 missed, and **85.87% total coverage** (86% rounded). Package entry-point coverage is not fully represented by pytest; it is separately exercised through an isolated wheel installation and CLI smoke test.

| Component | Coverage |
|---|---:|
| CLI command handlers | 68% |
| CLI parser | 100% |
| Budget CLI | 99% |
| Models | 79–100% by module |
| SQLite storage | 84–92% by module |
| Validators | 78% |
| **Total** | **85.87%** |

The primary CLI module was split into `cli.py` (369 lines) and `cli_parser.py` (160 lines); all application and test Python files are below 500 lines. Coverage is not a substitute for threat modelling, runtime-provider tests, or semantic evaluation.

## Packaging and install checks

| Check | Result | Evidence |
|---|---|---|
| Python compilation | PASS | `compileall` completed without errors |
| Wheel build | PASS | Built without build isolation or network dependency download |
| Wheel | PASS | `truth_engine-0.2.0-py3-none-any.whl`, 55,691 bytes |
| SHA-256 | RECORDED | `b272d4e4c39645197307689801c488c7336d2420a929c190ba2eff0136daeda7` |
| Archive integrity | PASS | `zipfile.testzip()` returned `None`; 25 members |
| Isolated installation | PASS | Installed into a fresh target directory using `pip --target` |
| Package import | PASS | Imported from isolated target |
| Installed CLI version | PASS | Printed `TRUTH ENGINE v5.0 MVP 0.2.0`, matching package metadata |
| Installed CLI help | PASS | Help command rendered successfully |

## Functional and security-oriented checks

| Area | Result | Evidence |
|---|---|---|
| Pilot fixtures | PASS | 25 English draft cases validated |
| Comparison matrix | PASS | 25 cases × 3 conditions × 1 trial = 75 planned slots; no duplicate or missing slots |
| Result template | PASS | 75 blank results remain unscored; blanks are not converted to zero |
| Schema export | PASS | 10 schemas exported, including `budget_reservation.schema.json` |
| Offline record lifecycle | PASS | Init, run creation, claim/evidence/link import, link review, adjudication, transition, export and audit verification |
| Claim guard | PASS | A claim cannot become SUPPORTED from model suggestion alone; reviewed link conditions are required |
| Record tamper detection | PASS | Direct `claims.body_json` tampering is detected; audit command returned exit code 5 |
| Budget advisory check | PASS | Explicitly reports `advisory_only=true` and `may_send_request=false` |
| Atomic reservation | PASS | SQLite write transaction prevents two local concurrent requests from consuming the same remaining budget |
| Idempotency | PASS | Duplicate request keys are denied and recorded in the audit chain |
| Settlement | PASS | Actual token/cost/time usage is recorded, including overruns; double settlement is rejected |
| Release | PASS | Reservation release requires explicit confirmation that the provider request never started and a reason |
| Reservation integrity | PASS | Reservation payload/hash/index tampering is detected by audit verification |
| Database migration | PASS | Development schemas 1.0.0, 1.1.0 and 1.2.0 migrate to 1.3.0 with preservation tests |
| Budget report | PASS | Reports active reservations, reserved headroom, observed usage and remaining caps |

## Budget and latency smoke test

The offline CLI smoke test created a single-user run with explicit call capability and a monetary ceiling, requested an advisory check, created an atomic reservation, and settled externally supplied observed usage. Audit verification reported a valid chain and current-record integrity references.

No provider request was sent. The provider/pricing label in the smoke test is metadata used to exercise the lifecycle, not an authenticated price quote or a real provider bill.

The local duration counter conservatively adds per-request durations. It is not yet a true monotonic end-to-end run deadline; the future provider orchestrator must separately measure queueing, parallel wall-clock latency, cancellation and provider response time.

## Current evaluation inventory

- Public pilot stimuli: 25 English draft cases.
- Conditions: `BASE_MODEL`, `V4_0`, `V5_0_KERNEL`.
- Planned slots: 75.
- Model outputs: 0.
- Adjudicated scores: 0.
- Tested model versions/commits: 0.

The inventory is an engineering and evaluation-pipeline input. It is not a completed benchmark, validated gold set, held-out set, or evidence of improved truthfulness, reduced hallucination, or reduced sycophancy.

## Known limitations and remaining gates

1. No model-provider adapter exists. The MVP does not send requests, retry them, cancel them, authenticate price snapshots, or reconcile provider invoices.
2. Price estimates use simple input/output token rates. Cached input, reasoning-token categories, image/audio/video modalities, batch pricing, provider discounts and taxes require provider-specific price schemas before claiming comprehensive cost accounting.
3. The current duration accumulator is not true end-to-end monotonic wall-clock measurement; real timeout and cancellation enforcement belongs in the provider orchestrator.
4. SQLite reservations coordinate only clients sharing the same local database. They are not a multi-host quota service.
5. A reservation with an ambiguous post-submit outcome remains active until manually reconciled; there is no automatic provider-status reconciler.
6. SQLite encryption, backup/restore automation, remote audit anchoring, authenticated reviewers, and protected hold-out storage are not implemented.
7. GitHub CI and PR checks must pass on the actual pushed head before merge. Branch protection/required-check enforcement is a separate repository configuration and is not assumed.
8. Model-level comparative runs and qualified adjudication remain required before any efficacy claim.

## Reproducibility artifacts

The source, tests, configuration, and public draft fixtures are included in the v5.0 branch. Generated databases, cost records, credentials, caches, coverage files and private evaluation material must not be committed.