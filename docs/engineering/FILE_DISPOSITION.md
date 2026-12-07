# v5.0 English-Only Branch — File Disposition Record

**Target branch:** `development/v5.0-mvp-english-only`  
**Base:** current English-only `main` snapshot `13a4710f32299b2ff3f73677cb73ac318ca3deee`  
**Decision:** omit Arabic-language documentation and Arabic-language pilot files from the new v5.0 implementation branch, as directed by the repository owner.

## Scope of the deletion decision

The v5.0 branch is based on the current `main` tree, which contains nine English-language files and no Arabic-language file paths. Therefore, the v5.0 work does not need to issue a second set of deletions against that base. Earlier reviewed v4.0 and v4.1 snapshots are used as references only. Historical branches, prior commits, and uploaded reference files are not altered by this v5.0 branch operation.

## Arabic-language paths in the earlier v4.0 publication snapshot

The earlier 15-file v4.0 publication snapshot contained these Arabic-language files, none of which are present in the current `main` base used for v5.0:

- `README_AR.md`
- `INSTALLATION_AR.md`
- `evaluation/EVALUATION_GUIDE_AR.md`
- `examples/ILLUSTRATIVE_EXAMPLES_AR.md`
- `prompts/QUICK_START_PROMPT_AR.md`
- `translations/ar/TRUTH_ENGINE_v4.0_UNIVERSAL_AR.md`

## Arabic-language paths in the historical v4.1 development branch

These files remain on `development/v4.1-modular-preview` as historical/reference material and are not copied into the new v5.0 branch:

- `development/v4.1/DESIGN_PROPOSAL_AR.md`
- `development/v4.1/SOURCE_GAP_MATRIX_AR.md`
- `evaluation/COMPARATIVE_RUNNER_GUIDE_AR.md`
- `evaluation/EVALUATION_GUIDE_AR.md`
- `evaluation/EVALUATION_PROTOCOL_v4.1_AR.md`
- `evaluation/PILOT_ADJUDICATION_KEYS_v4.1_AR.md`
- `evaluation/TRUTH_ENGINE_v4.1_PILOT_TESTS_AR.md`
- `prompts/QUICK_START_PROMPT_AR.md`
- `prompts/TRUTH_ENGINE_v4.1_MASTER_PROMPT_AR.md`
- `protocol/v4.1/AGENT_INDEPENDENCE_AND_SECURITY_AR.md`
- `protocol/v4.1/ANTI_SYCOPHANCY_AND_CRITICAL_PARTNERSHIP_AR.md`
- `protocol/v4.1/CLAIM_AND_EVIDENCE_LEDGER_AR.md`
- `protocol/v4.1/CORE_PROTOCOL_AR.md`
- `protocol/v4.1/UNCERTAINTY_DECISION_AND_EVALUATION_AR.md`
- `translations/ar/TRANSLATION_POLICY_AR.md`
- `translations/ar/TRUTH_ENGINE_v4.0_UNIVERSAL_AR.md`

The historical v4.1 development branch also contains `evaluation/NATIVE_ARABIC_PILOT_CASES.md`; that file is an Arabic-native evaluation source, not a translation file, and is likewise not copied into v5.0.

## Current v5.0 language boundary

- Repository documentation, code comments, schema descriptions, CI messages, pilot fixtures, and rubrics are English-only.
- The MVP evaluation-case contract accepts `language="en"` only.
- The presence of language-neutral fields in the data model does not establish support for Arabic runtime inputs or outputs.
- No Arabic/English parity or multilingual performance claim is made.
- The uploaded Arabic protocol and bilingual v4.1 branch remain reference sources only.

## Non-actions

- No historical commit has been rewritten.
- `development/v4.1-modular-preview` has not been modified or deleted.
- User-uploaded Arabic files have not been deleted from the conversation or local reference inventory.
- No held-out evaluation prompts or answer keys have been placed in this public repository.