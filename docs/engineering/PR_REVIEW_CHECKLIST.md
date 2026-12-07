# TRUTH ENGINE v5.0 MVP — Pull Request Review Checklist

## Branch and scope

- Target branch: `main`.
- Head branch: `development/v5.0-mvp-english-only`.
- Preserve the existing English v4.0 files, attribution and root documentation license.
- Do not copy or rewrite the historical v4.1 branch or its Arabic/reference files.
- Confirm the v5.0 head contains no Arabic-language file paths or Arabic-script contents.
- Confirm no build output, virtual environment, cache, coverage database, credentials, local SQLite database, or private hold-out material is committed.

## Required local evidence

- 107 tests pass on the current code snapshot.
- `compileall` passes.
- Wheel builds without downloading build dependencies and installs into an isolated target.
- Installed CLI version matches package metadata.
- Public pilot fixture inventory validates: 25 English cases.
- Matrix validates: 75 unique planned slots.
- Offline record, audit, budget reserve/settle/release and tamper checks pass.
- Cost and latency limitations are accurately disclosed.

## Required GitHub evidence before merge

- PR diff reviewed for unintended file deletions or stale v4.1 inclusion.
- Push workflow completes successfully on the exact PR head.
- Pull-request workflow completes successfully on the exact PR head for Python 3.11, 3.12 and 3.13.
- Re-run the diff and head-SHA checks after any final update.
- Use squash merge with the expected head SHA only after the preceding checks pass.

## Known non-blocking post-MVP limitations to keep visible

- No provider execution, web retrieval, multi-agent orchestration, MCP, Skill, API, Plugin or UI.
- No authenticated provider price feed, full multimodal billing model, request cancellation or invoice reconciliation.
- No monotonic end-to-end wall-clock deadline enforcement.
- SQLite reservations are local to a shared database and are not a distributed quota service.
- The public pilot is unscored; no efficacy claim is allowed.
- Code license remains unresolved; the package must not be described as open-source until a code license is selected and applied.