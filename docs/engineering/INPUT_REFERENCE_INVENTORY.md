# Input Reference Inventory and Branch Disposition

**Review date:** 2026-12-07
**Current implementation:** local v5.0 MVP schema 1.3.0 / package 0.2.0; 107 tests passed, 85.83% measured coverage.  
**Purpose:** Record which uploaded and repository materials informed the v5.0 work and prevent accidental merging of stale or Arabic-language variants.

## Uploaded references

| Input | Treatment | Notes |
|---|---|---|
| `TRUTH-ENGINE-v4.0-publication.zip` (uploaded twice) | Reference only | One mounted archive was inspected. The archive contains the 15-file v4.0 publication, including Arabic files. It is not copied wholesale into v5.0. |
| `TRUTH_ENGINE_v4.0_UNIVERSAL_AR.md` | Reference only; not copied | Arabic protocol upload is not included in the English-only v5.0 tree. |
| Earlier `TRUTH_ENGINE_v5.0_Architecture_and_Implementation_Specification_DRAFT.md` | Superseded reference | Earlier 58 KB draft; not the current specification. |
| `TRUTH_ENGINE_v5.0_Architecture_and_Implementation_Specification_DRAFT (1).md` | Primary architecture source | Latest uploaded Draft v0.3 (about 78 KB); revised into v0.4 and stored under `docs/architecture/`. |
| `TRUTH_ENGINE_v5.0_Traceability_and_Gap_Register.md`, `(1)`, `(2)` | Duplicate references | All three mounted copies have the same SHA-256; one canonical copy informs the v5.0 register. |
| `TRUTH_ENGINE_v5.0_Traceability_Matrix.csv` | Primary requirement map | 103 requirement/gap rows after implementation and cost/latency additions; see the CSV as the source of record. 30 v4.0 requirements, 32 v4.1 requirements, 23 v5.0 additions, and 18 identified gaps. |
| `TRUTH_ENGINE_v5.0_Draft_Engineering_Critique.md` | Review input | 1 critical, 12 high-priority, and 12 medium-priority findings; closure status is appended in the current branch version. |

## GitHub source snapshot

- `main`: `13a4710f32299b2ff3f73677cb73ac318ca3deee` at the v5.0 branch-start snapshot.
- `development/v4.1-modular-preview`: `8c1a735a40aa1271d046c8baaac55dfe7926498c`.
- `main` at the recorded snapshot contains nine files and no Arabic-language file paths.
- `development/v4.1-modular-preview` remains a separate historical branch and contains bilingual material. It is not merged into the v5.0 English-only branch.
- The existing PR #1 originally pointed to the old v4.1 candidate commit rather than the local MVP implementation. The v5.0 PR branch must be rebased/reset to the recorded current `main` snapshot before review.

## v5.0 branch disposition

- Preserve the current English v4.0 protocol, root `LICENSE`, `NOTICE.md`, and relevant English reference documents from current `main`.
- Add the Python package, tests, English-only pilot, docs, and CI workflow from the MVP workspace.
- Do not copy `README_AR.md`, `INSTALLATION_AR.md`, Arabic protocol translations, Arabic evaluation fixtures, or Arabic v4.1 modules into the v5.0 branch.
- Do not rewrite or delete the historical v4.1 branch or prior commits. Its Arabic content remains only as a historical source outside the v5.0 implementation branch.
- Do not place hidden evaluation prompts or answer keys in the public repository.

This file inventory describes branch content only. It does not imply that previous Git history or user-uploaded reference files have been deleted.

## Cost and latency additions

The owner requested explicit controls for token use, model-call count, review rounds, per-call time, aggregate time, cost ceilings and multi-agent fan-out. The v5.0 implementation adds mode budgets, atomic local reservations, idempotency keys, settlement and explicit release. It does not yet authenticate provider price data, execute provider calls, cancel requests, measure true end-to-end wall-clock time, or coordinate budgets across hosts. See `docs/protocol/COST_AND_LATENCY_POLICY.md` and `docs/engineering/TEST_AND_QUALITY_REPORT.md`.