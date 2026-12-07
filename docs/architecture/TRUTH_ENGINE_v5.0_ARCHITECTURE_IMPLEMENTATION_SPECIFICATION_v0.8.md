# TRUTH ENGINE v5.0
## Architecture & Implementation Specification — v0.8

**Status:** Draft implementation candidate; not a stable release.  
**Repository:** https://github.com/salim-hub6/TRUTH-ENGINE  
**Review snapshot:** 2026-12-07  
**Purpose:** This index is the canonical entry point to the modular v5.0 architecture specification. It replaces the monolithic v0.7 document to keep each maintainable specification file below 500 lines without dropping its requirements.

## Architectural decision

TRUTH ENGINE v5.0 is a provider-neutral verification framework with a small executable Core, deterministic validation, explicit capability and security boundaries, an offline CLI, and optional adapters added only after the Core is stable. The seven v4.0 layers remain a conceptual workflow map; they are not seven mandatory model calls.

The first MVP is a local, single-user Python package using Pydantic contracts, SQLite, JSON/JSONL interchange, a CLI, and tests. It does not call model providers or the internet and does not include Skill, MCP, API, Plugin, web UI, or multi-agent orchestration.

## Specification modules

| Part | Document | Scope |
|---|---|---|
| 1 | [Architecture, goals, product shape, capabilities and execution modes](TRUTH_ENGINE_v5.0_SPEC_PART_1_ARCHITECTURE.md) | Objectives, non-goals, v4.x inheritance, system design, Core Kernel, capability profiles, FAST/STANDARD/DEEP budgets |
| 2 | [Data contracts and deterministic enforcement](TRUTH_ENGINE_v5.0_SPEC_PART_2_DATA_CONTRACTS_AND_ENFORCEMENT.md) | Run/Claim/Evidence/Link/Check/AuditEvent/BudgetReservation, evaluation contracts, module contracts, validators, state transitions |
| 3 | [Security and adapters](TRUTH_ENGINE_v5.0_SPEC_PART_3_SECURITY_AND_ADAPTERS.md) | Trust zones, local security, untrusted data, prompt injection, provider/tool/Skill/MCP/API boundaries |
| 4 | [Evaluation, repository and migration](TRUTH_ENGINE_v5.0_SPEC_PART_4_EVALUATION_AND_MIGRATION.md) | Test-set governance, pilot design, language policy, repository structure, technology, licensing and v4.0/v4.1 migration |
| 5 | [Acceptance, governance and implementation status](TRUTH_ENGINE_v5.0_SPEC_PART_5_GOVERNANCE_AND_ACCEPTANCE.md) | Acceptance criteria, unresolved gates, owner decisions, implementation evidence, remaining gaps and appendices |

## Normative companion policies

- [Adaptive Verification Policy](../protocol/ADAPTIVE_VERIFICATION_POLICY.md)
- [Execution Mode Policy](../protocol/EXECUTION_MODE_POLICY.md)
- [Targeted Counter-Check Policy](../protocol/COUNTER_CHECK_POLICY.md)
- [Cost and Latency Control Policy](../protocol/COST_AND_LATENCY_POLICY.md)

## Implementation and review records

- [MVP Boundary](MVP_BOUNDARY.md)
- [Implementation Status](../engineering/IMPLEMENTATION_STATUS.md)
- [Test and Quality Report](../engineering/TEST_AND_QUALITY_REPORT.md)
- [Requirement Traceability and Gap Register](../engineering/TRACEABILITY_AND_GAP_REGISTER.md)
- [Traceability Matrix](../engineering/TRACEABILITY_MATRIX.csv)
- [Engineering Critique and Closure Register](../engineering/DRAFT_ENGINEERING_CRITIQUE.md)
- [File Disposition](../engineering/FILE_DISPOSITION.md)

## Current status summary

The local MVP has 107 passing tests and 85.83% measured statement coverage on Python 3.13.5. The package wheel builds and installs in an isolated target. It validates 25 English draft pilot fixtures and a 75-slot comparison matrix, but there are no model outputs or adjudicated scores. Provider cost and latency enforcement is partially designed and locally budgeted; true provider billing, cancellation and end-to-end wall-clock enforcement remain post-MVP.

A passing deterministic validator proves only the programmed condition. It does not establish factual truth or model-level efficacy.