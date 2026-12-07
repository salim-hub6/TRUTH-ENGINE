# Security Policy

## Scope

The current TRUTH ENGINE v5.0 MVP is a local, single-user Python package. It validates structured records and stores them in a SQLite database. It does not currently expose a network service, MCP server, model-provider adapter, web retriever, or external-action interface.

## Reporting

Do not publish credentials, personal information, confidential evidence packets, or private evaluation cases in public issues. For a security report, provide a minimal reproduction without secrets and identify the affected commit and Python version. Until a private reporting channel is configured for this repository, avoid submitting sensitive details to public issue trackers.

## Current security boundaries

- Imported records are untrusted and the CLI import path cannot claim `ENGINE_VALIDATOR` provenance.
- The CLI rejects a database path that is a symbolic link and uses read/write-only SQLite opens after explicit initialization.
- Non-standard JSON constants and duplicate JSON object keys are rejected during JSONL parsing.
- New runs must start at `CREATED`; later states can be reached only through the state-transition method.
- `SUPPORTED`, `PARTIALLY_SUPPORTED` and `CONTRADICTED` claim states require qualifying, completed human/expert-reviewed evidence links. Model proposals alone do not satisfy adjudication.
- Private held-out evaluation cases and non-public evidence require explicit export opt-in.
- SQL values are parameterized; identifiers are selected from fixed internal mappings.
- JSONL and CSV inputs are size-limited.
- Batch imports are transactional.
- Check records must refer to an existing subject within the same run.
- Local database files are mode-restricted on POSIX systems where permissions are supported.
- Audit records use an append-only database trigger plus a hash chain, but this is not a tamper-proof remote audit mechanism.
- Every prospective model request requires an atomic local reservation before it is sent. A missing cost ceiling, missing attributable price snapshot, missing declared model-call capability, reused request key, or exceeded budget blocks reservation. The core stores no hard-coded provider price list.
- Advisory checks, reservation creation, settlement and release are audit events. Usage can be supplied by a local operator in the MVP and is not cryptographically attested by a provider integration. Duplicate idempotency keys are denied and logged. Reservations do not expire automatically; release requires explicit confirmation that no provider request started or incurred a charge.
- A recorded cost/time overrun is retained for audit and reported; it must block subsequent calls rather than be hidden or normalized away.
- The database is not encrypted by this package. Use disk encryption and avoid storing secrets.

## Out of scope for this MVP

SSRF, web redirects, MCP authorization, remote API authentication, multi-user isolation, sandbox escapes, provider credential handling, and external mutation actions are not active features because those components are not included. They must receive dedicated threat models and tests before implementation.


## Local data handling

- Store only the minimum information required for a run. Do not store API keys, passwords, authentication tokens, or unnecessary personal/sensitive source content.
- The database is not encrypted by this package. Use full-disk encryption and protect the account that owns the database file.
- POSIX database files are restricted to owner read/write where supported. Windows ACLs are not configured by this package.
- There is no automatic retention/deletion policy or dedicated backup/restore command yet. Users must back up important databases before upgrades and manage retention at the filesystem level.
- Local reviewer IDs and actor labels are user-supplied metadata, not authenticated identities.
- Private held-out cases must not be placed in the public repository. Store them in a private repository or controlled evaluation service.


## Budget reservation lifecycle

- `budget check` is diagnostic only and explicitly reports `advisory_only=true` and `may_send_request=false`.
- `budget reserve` is the authoritative local gate. The adapter must use the exact approved request estimates and reservation ID for the corresponding request.
- `budget record` settles an active reservation using observed provider usage. A settlement cannot be repeated.
- `budget release` is permitted only with `--not-started-confirmed`; an ambiguous or possibly billed request must remain reserved until reconciled.
- Request keys are unique per run and constrained to safe ASCII characters. They are local idempotency identifiers, not a provider-side idempotency guarantee.
- Price-source strings are provenance labels only. The offline core cannot authenticate their origin, freshness or accuracy.