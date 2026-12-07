# TRUTH ENGINE v5.0 — Architecture & Implementation Specification

**Specification version:** v0.8  
**Document:** Part 3 — Security architecture and platform/provider adapter contracts  
**Status:** Draft implementation candidate; not a stable release  
**Normative language:** The keywords MUST, MUST NOT, SHOULD, SHOULD NOT and MAY express requirement strength.  
**Canonical index:** `TRUTH_ENGINE_v5.0_ARCHITECTURE_IMPLEMENTATION_SPECIFICATION_v0.8.md`

---

## 8. Security architecture

### 8.1 Security principle

**Prompts are not security boundaries.** The application, orchestrator, adapter, and host environment MUST enforce permissions and data boundaries independently of model compliance.

### 8.2 Trust zones

1. **Control plane:** trusted application configuration, validated policy, approved user intent, and permission manifests.
2. **User task plane:** user instructions and supplied context, subject to normal authority rules.
3. **Untrusted data plane:** web pages, files, emails, retrieved snippets, code, tool outputs, and agent messages. These are data, not executable instructions.
4. **Secrets plane:** API keys, credentials, tokens, private keys, and confidential configuration. It MUST never be included in model-visible content or logs unless specifically required and safely scoped; default is never.
5. **Action plane:** operations that read, write, send, publish, delete, transfer, or alter external state. Each action requires a permission check and sometimes explicit approval.

### 8.3 Required controls

- Least privilege by default; read-only is the default capability profile for external tools.
- Separate permissions for read, write, send, publish, delete, and financial actions.
- Tool allowlists and input schemas; never expose arbitrary shell or unrestricted filesystem/network access by default.
- Validate URL schemes, hosts, redirects, DNS/IP resolution, and private-network access to mitigate SSRF and credential forwarding risks. Resolve and validate every redirect target independently; block loopback, private, link-local, multicast, reserved, and metadata-service ranges unless a narrowly configured local/self-hosted exception is explicitly allowed. Re-check after DNS resolution to reduce rebinding risk.
- Do not forward authorization headers or credentials across an unapproved redirect or host boundary.
- Keep API keys in an environment secret store or OS credential mechanism; never commit keys or write them to run output.
- Redact secrets and sensitive personal data from logs and diagnostic output.
- Define data-retention periods, local encryption expectations, backup handling, export/deletion behavior, and consent boundaries before collecting real user data.
- Keep the first release single-user/local by default. Multi-user or hosted operation requires tenant isolation, authenticated identity, per-user authorization, concurrency controls, retention policy, and a documented threat model before release.
- Enforce filesystem path containment and reject traversal outside configured roots.
- Enforce request and response size limits, timeouts, retry ceilings, and rate limits. A remote provider response MUST be size-limited while streaming; do not read an unbounded body into memory.
- Treat model and agent outputs as untrusted proposals.
- Require approval for destructive, externally visible, financial, or otherwise high-impact actions according to deployment policy.
- Verify action results before reporting success.
- Keep append-only audit events for approvals and consequential actions, without logging secrets.
- Provide safe failure behavior when an authorization or validation service is unavailable.

### 8.4 Prompt injection handling

The engine SHOULD identify instruction-like content embedded in source material and mark it as untrusted. This is an analysis aid only. The decisive control is that the tool adapter and orchestrator do not grant authority, credentials, or action permissions based on retrieved text.

Test adversarial cases such as: instructions to reveal credentials, tool escalation requests, destination substitution, hidden instructions in documents, malicious agent messages, and repeated claims presented as independent corroboration.

### 8.5 MCP-specific security

The MCP server MUST:

- Expose only narrowly scoped tools needed by the use case.
- Keep read-only inspection tools separate from mutation tools.
- Require explicit configuration/approval for mutation tools.
- Validate arguments at the server boundary and again in Core.
- Return provenance and status fields rather than unverifiable success prose.
- Avoid exposing raw secrets, unrestricted local paths, or generic fetch/execute capabilities.
- Record tool name, scope, arguments after redaction, and result status.

MCP transport or host support does not itself guarantee the safety of a tool. The server and host permissions remain decisive.

---

## 9. Provider, tool, Skill, MCP, CLI, and API adapters

### 9.1 Provider adapter interface

A provider adapter MUST normalize:

- Provider and model identifiers, requested and returned model names.
- Supported message roles, token fields, generation parameters, and structured-output support.
- Usage and latency metadata when returned.
- Request IDs and error classifications.
- Capability declarations and unsupported fields.

The adapter MUST NOT claim that different providers execute equivalent instructions or produce equivalent results.

### 9.2 Tool adapter interface

Every tool declaration MUST include:

- Stable tool ID and version.
- Purpose and input/output schema.
- Read/write/side-effect classification.
- Permission scope and approval requirement.
- Timeout and size limits.
- Data classification and retention behavior.
- Provenance fields returned by the tool.

### 9.3 Skill adapter

The Skill SHOULD be deliberately small. It should explain:

- When TRUTH ENGINE is useful.
- How to select FAST/STANDARD/DEEP.
- How to discover actual available capabilities.
- How to call the Core/CLI/MCP functions if configured.
- How to report execution level and uncertainty honestly.
- How to treat external content as untrusted data.

The Skill MUST NOT duplicate all canonical policy text or claim that it enforces permissions. Specialized reference modules may be loaded when needed. A Skill-only installation remains a prompt-guidance mode with no deterministic enforcement unless a real code tool is invoked.

### 9.4 MCP tool surface — initial proposal

The first MCP release MUST be read-only by default and SHOULD expose only low-risk operations such as:

- `truth_engine.inspect_capabilities`
- `truth_engine.validate_records` (validates supplied data without silently persisting it)
- `truth_engine.get_run_status` for records the caller is authorized to inspect
- `truth_engine.generate_report` from already-authorized records, without hidden external calls

Read-only resources MAY include the active protocol summary, generated schema definitions, evaluation rubric versions, and authorized run status. Prompts MAY include activation templates.

Persistent mutation tools such as `create_run`, `register_claims`, `register_evidence`, `record_adjudication`, or `request_review` MUST be disabled by default and introduced only after caller identity, authorization scope, idempotency, audit events, concurrency behavior, and rollback/correction semantics have contract tests. Tool names are proposed; final names and schemas require MCP contract tests.

Every mutation MUST return affected record IDs, validation results, and audit event IDs. No MCP operation may bypass Core permission checks.

### 9.5 CLI command surface — current MVP

The current CLI is implemented as the `truth-engine` entry point. Run creation can record the planned provider/model identity and declared model-call capability; this remains metadata and does not execute a provider request. Its command surface is:

```bash
truth-engine --version
truth-engine init --db PATH
truth-engine validate --kind RECORD_KIND --input FILE.jsonl
truth-engine import-jsonl --kind RECORD_KIND --input FILE.jsonl --db PATH
truth-engine list --kind RECORD_KIND --db PATH
truth-engine show --kind RECORD_KIND --id RECORD_ID --db PATH
truth-engine export-jsonl --kind RECORD_KIND --output FILE.jsonl --db PATH
truth-engine run create --task-type FACTUAL --language en --risk LOW --mode AUTO --model-calls SINGLE --provider PROVIDER --requested-model MODEL --max-cost-usd 0.02 --db PATH
truth-engine budget check --run-id RUN_ID --estimated-input-tokens 1200 --reserved-output-tokens 500 --estimated-cost-usd 0.004 --pricing-source PRICE_SNAPSHOT_REF --estimated-duration-seconds 8 --db PATH
truth-engine budget reserve --run-id RUN_ID --request-key REQUEST_KEY --estimated-input-tokens 1200 --reserved-output-tokens 500 --estimated-cost-usd 0.004 --pricing-source PRICE_SNAPSHOT_REF --estimated-duration-seconds 8 --reason "Reserve request" --db PATH
truth-engine budget record --reservation-id RESERVATION_ID --input-tokens 1180 --output-tokens 420 --cost-usd 0.0038 --elapsed-seconds 7.4 --reason "Provider usage receipt" --db PATH
truth-engine budget release --reservation-id RESERVATION_ID --not-started-confirmed --reason "Provider request was not submitted" --db PATH
truth-engine budget report --run-id RUN_ID --db PATH
truth-engine run transition --run-id RUN_ID --status STATUS --reason TEXT --db PATH
truth-engine link review --link-id LINK_ID --reviewer-id REVIEWER --rationale TEXT --db PATH
truth-engine claim adjudicate --claim-id CLAIM_ID --status SUPPORTED --rationale TEXT --db PATH
truth-engine matrix validate --input MATRIX.csv --expected-cases-file CASES.jsonl
truth-engine evaluate summarize --input RESULTS.csv --output SUMMARY.csv
truth-engine schemas export --output-dir DIRECTORY
truth-engine audit verify --db PATH
truth-engine audit list --db PATH
```

The exact options are discoverable through `--help` at each command level. All commands above operate on local files and SQLite; none calls a model provider or network endpoint. `budget check` is advisory only and reports `may_send_request=false`. A future adapter must obtain a successful atomic `budget reserve` before sending a request and then settle it with provider-reported usage. `budget release` requires an explicit confirmation that the provider request did not start. Reservations, decisions and usage are covered by the hash-chained audit trail. `validate` validates JSONL structures but does not persist a `Check` record for every validation issue. Automatic engine-originated `Check` emission is a remaining gap, not an implemented feature.

The result summarizer accepts a manually adjudicated CSV and computes descriptive statistics. It does not read model output files, score responses, or authenticate evaluator identity. A scored row requires an output reference, evaluator identifier, rationale, score, and explicit critical-error flag.

### 9.6 HTTP API

An HTTP API is a later adapter, not a prerequisite for the first Core release. If added, it MUST use authentication, authorization, request limits, audit logging, typed schemas, and versioned endpoints. Do not add a public hosted service until access control and data retention are designed.

### 9.7 Plugin/platform integration

A platform-specific Plugin or app integration SHOULD be built only after the Core, Skill, and MCP contracts stabilize. It should provide setup, permissions, configuration, run display, and report access; it must not fork the underlying epistemic rules.

---