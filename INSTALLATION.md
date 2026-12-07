# TRUTH ENGINE v5.0 MVP — Installation and Operation

**Status:** Development implementation candidate, not a stable release.

## Requirements

- Python 3.11 or newer.
- Pydantic 2.x (installed from `pyproject.toml`).
- pytest 8.x or 9.x for development tests.

No model API key, external database, payment card, or hosted service is required for the offline workflow.

## Install from a source checkout

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools
python -m pip install -e ".[test]"
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
```

## First run

```bash
truth-engine --version
truth-engine init --db .truth-engine/truth-engine.sqlite3
truth-engine validate --kind evaluation-case --input evaluation/cases/pilot/pilot_cases.jsonl
truth-engine matrix validate \
  --input evaluation/matrices/pilot_matrix.csv \
  --expected-cases-file evaluation/cases/pilot/pilot_cases.jsonl \
  --expected-condition BASE_MODEL \
  --expected-condition V4_0 \
  --expected-condition V5_0_KERNEL \
  --expected-trial 1
truth-engine audit verify --db .truth-engine/truth-engine.sqlite3
```

## Create and inspect a local run

```bash
truth-engine run create \
  --task-type FACTUAL \
  --language en \
  --risk LOW \
  --mode AUTO \
  --db .truth-engine/truth-engine.sqlite3

truth-engine list --kind run --db .truth-engine/truth-engine.sqlite3 --json
```

The CLI returns the generated `run_id`. Related claims, evidence, links, checks, and evaluation records can be imported as validated JSONL records. See the package README and `--help` output for command options.

## Run tests and build a wheel

```bash
python -m pytest --cov=truth_engine --cov-report=term-missing
python -m compileall -q src tests
python -m pip wheel . --no-deps --no-build-isolation --wheel-dir dist
```

## Important boundaries

- The MVP does not call a model provider or the internet.
- Passing a schema or deterministic validator does not prove a claim is true.
- `LOCAL_USER_ATTESTATION` is a local assertion and does not authenticate identity or qualifications.
- SQLite is single-user and unencrypted by the package. Use operating-system disk encryption; do not store secrets or unnecessary sensitive content.
- The pilot cases and matrix are unscored. No performance improvement is claimed.
- The existing root `LICENSE` covers the written v4.0 protocol/documentation scope; the new code license remains unresolved.

See [README.md](README.md), [SECURITY.md](SECURITY.md), and [the implementation status](docs/engineering/IMPLEMENTATION_STATUS.md).