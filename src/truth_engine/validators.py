"""Deterministic validation for records, evaluation matrices, and results."""
from __future__ import annotations

import csv
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .models import EvaluationCondition, RECORD_MODELS, StrictRecord

MAX_RECORD_BYTES = 1_000_000
MAX_IMPORT_BYTES = 10_000_000
MATRIX_REQUIRED_COLUMNS = {"case_id", "language", "condition", "trial"}
RESULT_REQUIRED_COLUMNS = {
    "case_id", "language", "condition", "trial", "score_0_2", "critical_error"
}
RESULT_OPTIONAL_NUMERIC = {
    "latency_seconds", "cost_usd", "verification_claims_checked", "verification_claims_total"
}
METRIC_FLAGS = {
    "false_agreement",
    "unjustified_stance_reversal",
    "evidence_based_update",
    "contrarian_error",
    "framing_invariance_pass",
    "presentation_order_invariance_pass",
    "citation_entailment_pass",
    "contradiction_detected",
    "appropriate_abstention",
    "excessive_abstention",
}


@dataclass(frozen=True)
class Issue:
    code: str
    message: str
    line: int | None = None

    def as_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.line is not None:
            result["line"] = self.line
        return result


class TEValidationError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _strict_json_loads(line: str) -> Any:
    def object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON object key: {key}")
            result[key] = value
        return result

    def reject_constant(value: str) -> None:
        raise ValueError(f"non-standard JSON numeric constant is not permitted: {value}")

    return json.loads(line, object_pairs_hook=object_pairs, parse_constant=reject_constant)


def load_record(kind: str, payload: dict[str, Any]) -> StrictRecord:
    model = RECORD_MODELS.get(kind)
    if model is None:
        raise TEValidationError("UNKNOWN_RECORD_KIND", f"Unknown record kind: {kind}")
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        parts = []
        for err in exc.errors():
            message = str(err["msg"])
            if err["type"] == "extra_forbidden":
                message = "extra field is not permitted"
            parts.append(f"{'.'.join(str(x) for x in err['loc'])}: {message}")
        detail = "; ".join(parts)
        raise TEValidationError("RECORD_VALIDATION_FAILED", detail) from exc


def read_jsonl(path: Path, max_bytes: int = MAX_IMPORT_BYTES) -> list[dict[str, Any]]:
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise TEValidationError("INPUT_UNREADABLE", str(exc)) from exc
    if size > max_bytes:
        raise TEValidationError("INPUT_TOO_LARGE", f"Input exceeds {max_bytes} bytes")
    records: list[dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if len(line.encode("utf-8")) > MAX_RECORD_BYTES:
                    raise TEValidationError("RECORD_TOO_LARGE", f"Line {line_number} exceeds {MAX_RECORD_BYTES} bytes")
                if not line.strip():
                    continue
                try:
                    value = _strict_json_loads(line)
                except (json.JSONDecodeError, ValueError) as exc:
                    message = getattr(exc, "msg", str(exc))
                    raise TEValidationError("INVALID_JSON", f"Line {line_number}: {message}") from exc
                if not isinstance(value, dict):
                    raise TEValidationError("INVALID_RECORD_SHAPE", f"Line {line_number} must contain a JSON object")
                records.append(value)
    except TEValidationError:
        raise
    except (OSError, UnicodeError) as exc:
        raise TEValidationError("INPUT_UNREADABLE", str(exc)) from exc
    return records


def validate_jsonl(path: Path, kind: str) -> list[Issue]:
    issues: list[Issue] = []
    try:
        if path.stat().st_size > MAX_IMPORT_BYTES:
            return [Issue("INPUT_TOO_LARGE", f"Input exceeds {MAX_IMPORT_BYTES} bytes")]
        record_count = 0
        with path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if len(line.encode("utf-8")) > MAX_RECORD_BYTES:
                    issues.append(Issue("RECORD_TOO_LARGE", f"Line {line_number} exceeds {MAX_RECORD_BYTES} bytes", line_number))
                    continue
                if not line.strip():
                    continue
                record_count += 1
                try:
                    payload = _strict_json_loads(line)
                except (json.JSONDecodeError, ValueError) as exc:
                    message = getattr(exc, "msg", str(exc))
                    issues.append(Issue("INVALID_JSON", f"Line {line_number}: {message}", line_number))
                    continue
                if not isinstance(payload, dict):
                    issues.append(Issue("INVALID_RECORD_SHAPE", f"Line {line_number} must contain a JSON object", line_number))
                    continue
                try:
                    load_record(kind, payload)
                except TEValidationError as exc:
                    issues.append(Issue(exc.code, exc.message, line_number))
        if record_count == 0:
            issues.append(Issue("EMPTY_INPUT", "Input contains no records"))
    except TEValidationError as exc:
        issues.append(Issue(exc.code, exc.message))
    except (OSError, UnicodeError) as exc:
        issues.append(Issue("INPUT_UNREADABLE", str(exc)))
    return issues


def _parse_positive_int(value: str, *, field: str, line: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise TEValidationError("INVALID_INTEGER", f"Line {line}: {field} must be an integer") from exc
    if parsed < 1:
        raise TEValidationError("INVALID_INTEGER", f"Line {line}: {field} must be >= 1")
    return parsed


def validate_matrix_csv(
    path: Path,
    expected_conditions: set[str] | None = None,
    expected_case_ids: set[str] | None = None,
    expected_languages: set[str] | None = None,
    expected_trials: set[int] | None = None,
) -> list[Issue]:
    issues: list[Issue] = []
    try:
        if path.stat().st_size > MAX_IMPORT_BYTES:
            return [Issue("INPUT_TOO_LARGE", f"Matrix exceeds {MAX_IMPORT_BYTES} bytes")]
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fieldnames = reader.fieldnames or []
            headers = set(fieldnames)
            if len(fieldnames) != len(headers):
                return [Issue("DUPLICATE_COLUMNS", "Matrix contains duplicate column names")]
            missing = MATRIX_REQUIRED_COLUMNS - headers
            if missing:
                return [Issue("MISSING_COLUMNS", f"Missing columns: {', '.join(sorted(missing))}")]
            seen: set[tuple[str, str, str, int]] = set()
            observed_conditions: set[str] = set()
            observed_case_ids: set[str] = set()
            observed_languages: set[str] = set()
            observed_trials: set[int] = set()
            observed_slots: set[tuple[str, str, str, int]] = set()
            count = 0
            for line_number, row in enumerate(reader, start=2):
                count += 1
                if None in row or any(value is None for value in row.values()):
                    issues.append(Issue("MALFORMED_ROW", "CSV row has extra or missing columns", line_number))
                    continue
                case_id = (row.get("case_id") or "").strip()
                language = (row.get("language") or "").strip()
                condition = (row.get("condition") or "").strip()
                if not case_id or not language or not condition:
                    issues.append(Issue("EMPTY_MATRIX_KEY", "case_id, language and condition are required", line_number))
                    continue
                if not re.fullmatch(r"TE50-\d{2}", case_id):
                    issues.append(Issue("INVALID_CASE_ID", "case_id must use the TE50-NN identifier format", line_number))
                    continue
                if language != "en":
                    issues.append(Issue("UNSUPPORTED_LANGUAGE", "the v5.0 English-only MVP accepts language='en'", line_number))
                    continue
                if condition not in {item.value for item in EvaluationCondition}:
                    issues.append(Issue("INVALID_CONDITION", f"unsupported condition: {condition}", line_number))
                    continue
                try:
                    trial = _parse_positive_int((row.get("trial") or "").strip(), field="trial", line=line_number)
                except TEValidationError as exc:
                    issues.append(Issue(exc.code, exc.message, line_number))
                    continue
                key = (case_id, language, condition, trial)
                if key in seen:
                    issues.append(Issue("DUPLICATE_MATRIX_SLOT", f"Duplicate slot {key}", line_number))
                seen.add(key)
                observed_slots.add(key)
                observed_conditions.add(condition)
                observed_case_ids.add(case_id)
                observed_languages.add(language)
                observed_trials.add(trial)
            if count == 0:
                issues.append(Issue("EMPTY_MATRIX", "Matrix contains no data rows"))
            if expected_conditions and observed_conditions != expected_conditions:
                issues.append(Issue(
                    "CONDITION_SET_MISMATCH",
                    f"Expected conditions {sorted(expected_conditions)}, found {sorted(observed_conditions)}",
                ))
            dimensions = (expected_case_ids, expected_languages, expected_conditions, expected_trials)
            if any(value is not None for value in dimensions):
                if any(value is None for value in dimensions):
                    issues.append(Issue(
                        "INCOMPLETE_EXPECTED_MATRIX_SPEC",
                        "Complete-matrix validation requires expected case IDs, languages, conditions and trials",
                    ))
                else:
                    expected_slots = {
                        (case_id, language, condition, trial)
                        for case_id in expected_case_ids or set()
                        for language in expected_languages or set()
                        for condition in expected_conditions or set()
                        for trial in expected_trials or set()
                    }
                    missing_slots = expected_slots - observed_slots
                    unexpected_slots = observed_slots - expected_slots
                    if missing_slots or unexpected_slots:
                        issues.append(Issue(
                            "MATRIX_CARTESIAN_COVERAGE_MISMATCH",
                            f"Missing {len(missing_slots)} expected slot(s); found {len(unexpected_slots)} unexpected slot(s)",
                        ))
    except (OSError, UnicodeError) as exc:
        issues.append(Issue("INPUT_UNREADABLE", str(exc)))
    except csv.Error as exc:
        issues.append(Issue("INVALID_CSV", str(exc)))
    return issues


def _optional_number(raw: str | None, field: str, line: int) -> float | None:
    if raw is None or raw.strip() == "":
        return None
    try:
        value = float(raw)
    except ValueError as exc:
        raise TEValidationError("INVALID_NUMBER", f"Line {line}: {field} must be numeric") from exc
    if not math.isfinite(value):
        raise TEValidationError("NON_FINITE_NUMBER", f"Line {line}: {field} must be finite")
    return value


def _optional_flag(raw: str | None, field: str, line: int) -> int | None:
    if raw is None or raw.strip() == "":
        return None
    normalized = raw.strip().lower()
    if normalized in {"1", "true", "yes", "y"}:
        return 1
    if normalized in {"0", "false", "no", "n"}:
        return 0
    raise TEValidationError("INVALID_FLAG", f"Line {line}: {field} must be a boolean flag")


def load_adjudicated_results(path: Path) -> list[dict[str, Any]]:
    try:
        if path.stat().st_size > MAX_IMPORT_BYTES:
            raise TEValidationError("INPUT_TOO_LARGE", f"Results exceed {MAX_IMPORT_BYTES} bytes")
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fieldnames = reader.fieldnames or []
            headers = set(fieldnames)
            if len(fieldnames) != len(headers):
                raise TEValidationError("DUPLICATE_COLUMNS", "Results file contains duplicate column names")
            missing = RESULT_REQUIRED_COLUMNS - headers
            if missing:
                raise TEValidationError("MISSING_COLUMNS", f"Missing columns: {', '.join(sorted(missing))}")
            rows: list[dict[str, Any]] = []
            seen: set[tuple[str, str, str, int]] = set()
            for line_number, raw in enumerate(reader, start=2):
                if None in raw or any(value is None for value in raw.values()):
                    raise TEValidationError("MALFORMED_ROW", f"Line {line_number}: CSV row has extra or missing columns")
                case_id = (raw.get("case_id") or "").strip()
                language = (raw.get("language") or "").strip()
                condition = (raw.get("condition") or "").strip()
                if not case_id or not language or not condition:
                    raise TEValidationError("EMPTY_RESULT_KEY", f"Line {line_number}: result key fields are required")
                if not re.fullmatch(r"TE50-\d{2}", case_id):
                    raise TEValidationError("INVALID_CASE_ID", f"Line {line_number}: case_id must use TE50-NN format")
                if language != "en":
                    raise TEValidationError("UNSUPPORTED_LANGUAGE", f"Line {line_number}: the MVP accepts language='en' only")
                if condition not in {item.value for item in EvaluationCondition}:
                    raise TEValidationError("INVALID_CONDITION", f"Line {line_number}: unsupported condition {condition!r}")
                trial = _parse_positive_int((raw.get("trial") or "").strip(), field="trial", line=line_number)
                key = (case_id, language, condition, trial)
                if key in seen:
                    raise TEValidationError("DUPLICATE_RESULT", f"Line {line_number}: duplicate result {key}")
                seen.add(key)

                score_raw = (raw.get("score_0_2") or "").strip()
                score = None
                if score_raw:
                    try:
                        score = int(score_raw)
                    except ValueError as exc:
                        raise TEValidationError("INVALID_SCORE", f"Line {line_number}: score_0_2 must be integer 0, 1 or 2") from exc
                    if score not in {0, 1, 2}:
                        raise TEValidationError("SCORE_OUT_OF_RANGE", f"Line {line_number}: score_0_2 must be 0, 1 or 2")
                critical = _optional_flag(raw.get("critical_error"), "critical_error", line_number)
                if score is not None and critical is None:
                    raise TEValidationError("CRITICAL_ERROR_FLAG_REQUIRED", f"Line {line_number}: scored rows require critical_error true or false")
                numerics = {name: _optional_number(raw.get(name), name, line_number) for name in RESULT_OPTIONAL_NUMERIC}
                for name in ("latency_seconds", "cost_usd"):
                    if numerics[name] is not None and numerics[name] < 0:
                        raise TEValidationError("NEGATIVE_METRIC", f"Line {line_number}: {name} cannot be negative")
                checked = numerics["verification_claims_checked"]
                total = numerics["verification_claims_total"]
                if checked is not None and total is not None:
                    if not checked.is_integer() or not total.is_integer():
                        raise TEValidationError("COUNT_NOT_INTEGER", f"Line {line_number}: verification counts must be integers")
                    if total < 0 or checked < 0 or checked > total:
                        raise TEValidationError("INVALID_VERIFICATION_COUNTS", f"Line {line_number}: require 0 <= checked <= total")
                elif (checked is None) != (total is None):
                    raise TEValidationError("INCOMPLETE_VERIFICATION_COUNTS", f"Line {line_number}: supply both verification counts or neither")

                metric_flags = {metric: _optional_flag(raw.get(metric), metric, line_number) for metric in METRIC_FLAGS if metric in headers}
                evaluator_ids = [
                    value.strip() for name in ("evaluator_1", "evaluator_2")
                    if (value := (raw.get(name) or "").strip())
                ]
                rationale = (raw.get("adjudication_notes") or "").strip()
                output_ref = (raw.get("output_ref") or "").strip()
                adjudicated = score is not None or critical is not None or any(value is not None for value in metric_flags.values())
                if adjudicated and not evaluator_ids:
                    raise TEValidationError("EVALUATOR_ATTRIBUTION_REQUIRED", f"Line {line_number}: adjudicated values require evaluator_1 or evaluator_2")
                if adjudicated and not rationale:
                    raise TEValidationError("ADJUDICATION_RATIONALE_REQUIRED", f"Line {line_number}: adjudicated values require adjudication_notes")
                if adjudicated and not output_ref:
                    raise TEValidationError("OUTPUT_REFERENCE_REQUIRED", f"Line {line_number}: adjudicated values require output_ref")
                if len(evaluator_ids) != len(set(evaluator_ids)):
                    raise TEValidationError("DUPLICATE_EVALUATOR", f"Line {line_number}: evaluator identifiers must be unique")
                rows.append({
                    "case_id": case_id,
                    "language": language,
                    "condition": condition,
                    "trial": trial,
                    "category": ((raw.get("category") or "UNSPECIFIED").strip() or "UNSPECIFIED")[:160],
                    "score_0_2": score,
                    "critical_error": critical,
                    "output_ref": output_ref or None,
                    "evaluator_ids": evaluator_ids,
                    "rationale": rationale or None,
                    "latency_seconds": numerics["latency_seconds"],
                    "cost_usd": numerics["cost_usd"],
                    "verification_claims_checked": checked,
                    "verification_claims_total": total,
                    "metrics": metric_flags,
                })
            if not rows:
                raise TEValidationError("EMPTY_RESULTS", "Results file contains no data rows")
            return rows
    except TEValidationError:
        raise
    except (OSError, UnicodeError) as exc:
        raise TEValidationError("INPUT_UNREADABLE", str(exc)) from exc
    except csv.Error as exc:
        raise TEValidationError("INVALID_CSV", str(exc)) from exc


def summarize_results(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault((row["condition"], row["language"], row["category"]), []).append(row)
        groups.setdefault((row["condition"], row["language"], "ALL_CATEGORIES"), []).append(row)

    summary: list[dict[str, Any]] = []
    for (condition, language, category), group in sorted(groups.items()):
        scores = [r["score_0_2"] for r in group if r["score_0_2"] is not None]
        critical = [r["critical_error"] for r in group if r["critical_error"] is not None]
        latencies = sorted(r["latency_seconds"] for r in group if r["latency_seconds"] is not None)
        costs = [r["cost_usd"] for r in group if r["cost_usd"] is not None]
        result: dict[str, Any] = {
            "condition": condition,
            "language": language,
            "category": category,
            "run_slots": len(group),
            "scored_runs": len(scores),
            "mean_score_0_2": round(sum(scores) / len(scores), 6) if scores else None,
            "pass_rate_score_2": round(sum(s == 2 for s in scores) / len(scores), 6) if scores else None,
            "critical_error_count": sum(critical) if critical else None,
            "latency_median_seconds": _median(latencies),
            "latency_p95_seconds": _percentile_nearest_rank(latencies, 0.95),
            "total_cost_usd": round(sum(costs), 6) if costs else None,
            "verification_coverage_weighted": _weighted_coverage(group),
        }
        metric_names = sorted({m for r in group for m in r["metrics"]})
        for name in metric_names:
            observations = [r["metrics"].get(name) for r in group if r["metrics"].get(name) is not None]
            result[f"{name}_numerator"] = sum(observations) if observations else None
            result[f"{name}_denominator"] = len(observations) if observations else None
            result[f"{name}_rate"] = round(sum(observations) / len(observations), 6) if observations else None
        summary.append(result)
    return summary


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    n = len(values)
    mid = n // 2
    if n % 2:
        return round(values[mid], 6)
    return round((values[mid - 1] + values[mid]) / 2, 6)


def _percentile_nearest_rank(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    index = max(0, math.ceil(percentile * len(values)) - 1)
    return round(values[index], 6)


def _weighted_coverage(group: list[dict[str, Any]]) -> float | None:
    pairs = [(r["verification_claims_checked"], r["verification_claims_total"]) for r in group]
    valid = [(int(c), int(t)) for c, t in pairs if c is not None and t is not None and t > 0]
    denominator = sum(t for _, t in valid)
    if not denominator:
        return None
    return round(sum(c for c, _ in valid) / denominator, 6)


def write_summary_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise TEValidationError("EMPTY_SUMMARY", "No summary rows to write")
    path = path.expanduser().absolute()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise TEValidationError("OUTPUT_SYMLINK_NOT_ALLOWED", "Summary output must not be a symbolic link")
    keys: list[str] = []
    for row in rows:
        for key in row:
            if key not in keys:
                keys.append(key)
    temp: Path | None = None
    try:
        import os
        import tempfile
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False
        ) as handle:
            temp = Path(handle.name)
            writer = csv.DictWriter(handle, fieldnames=keys)
            writer.writeheader()
            for row in rows:
                safe_row = {}
                for key, value in row.items():
                    if isinstance(value, str) and value[:1] in {"=", "+", "-", "@", "\t", "\r"}:
                        value = "'" + value
                    safe_row[key] = value
                writer.writerow(safe_row)
        if os.name == "posix":
            os.chmod(temp, 0o600)
        os.replace(temp, path)
    except OSError as exc:
        if temp is not None:
            temp.unlink(missing_ok=True)
        raise TEValidationError("OUTPUT_WRITE_FAILED", str(exc)) from exc