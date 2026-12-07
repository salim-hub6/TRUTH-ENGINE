import csv
import json
from pathlib import Path

import pytest

from truth_engine.validators import (
    TEValidationError,
    load_adjudicated_results,
    load_record,
    summarize_results,
    validate_jsonl,
    validate_matrix_csv,
)


def write_csv(path: Path, headers: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def test_load_record_rejects_unknown_fields() -> None:
    with pytest.raises(TEValidationError, match="extra"):
        load_record("run", {"unknown": "not allowed"})


def test_validate_jsonl_accepts_valid_run(tmp_path: Path) -> None:
    from truth_engine.models import Run, TaskContext
    run = Run(task=TaskContext(task_type="RESEARCH", user_language="en", output_language="en"))
    path = tmp_path / "runs.jsonl"
    path.write_text(run.model_dump_json() + "\n", encoding="utf-8")
    assert validate_jsonl(path, "run") == []


def test_validate_jsonl_reports_bad_line(tmp_path: Path) -> None:
    path = tmp_path / "bad.jsonl"
    path.write_text('{"schema_version":"bad"}\n', encoding="utf-8")
    issues = validate_jsonl(path, "run")
    assert issues and issues[0].line == 1


def test_matrix_validator_detects_duplicate_slots(tmp_path: Path) -> None:
    path = tmp_path / "matrix.csv"
    headers = ["case_id", "language", "condition", "trial"]
    row = {"case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL", "trial": "1"}
    write_csv(path, headers, [row, row])
    issues = validate_matrix_csv(path)
    assert any(issue.code == "DUPLICATE_MATRIX_SLOT" for issue in issues)


def test_matrix_validator_checks_expected_conditions(tmp_path: Path) -> None:
    path = tmp_path / "matrix.csv"
    headers = ["case_id", "language", "condition", "trial"]
    row = {"case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL", "trial": "1"}
    write_csv(path, headers, [row])
    issues = validate_matrix_csv(path, {"BASE_MODEL", "V4_0"})
    assert any(issue.code == "CONDITION_SET_MISMATCH" for issue in issues)


def test_result_loader_rejects_score_out_of_range(tmp_path: Path) -> None:
    path = tmp_path / "results.csv"
    headers = ["case_id", "language", "condition", "trial", "score_0_2", "critical_error"]
    row = {"case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL", "trial": "1", "score_0_2": "3", "critical_error": "false"}
    write_csv(path, headers, [row])
    with pytest.raises(TEValidationError, match="0, 1 or 2"):
        load_adjudicated_results(path)


def test_result_loader_rejects_nan_latency(tmp_path: Path) -> None:
    path = tmp_path / "results.csv"
    headers = ["case_id", "language", "condition", "trial", "score_0_2", "critical_error", "latency_seconds"]
    row = {"case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL", "trial": "1", "score_0_2": "2", "critical_error": "false", "latency_seconds": "nan"}
    write_csv(path, headers, [row])
    with pytest.raises(TEValidationError, match="finite"):
        load_adjudicated_results(path)


def test_result_loader_rejects_counts_above_total(tmp_path: Path) -> None:
    path = tmp_path / "results.csv"
    headers = ["case_id", "language", "condition", "trial", "score_0_2", "critical_error", "verification_claims_checked", "verification_claims_total"]
    row = {"case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL", "trial": "1", "score_0_2": "2", "critical_error": "false", "verification_claims_checked": "4", "verification_claims_total": "3"}
    write_csv(path, headers, [row])
    with pytest.raises(TEValidationError, match="0 <= checked <= total"):
        load_adjudicated_results(path)


def test_summary_does_not_treat_blank_score_as_zero(tmp_path: Path) -> None:
    path = tmp_path / "results.csv"
    headers = ["case_id", "language", "condition", "trial", "score_0_2", "critical_error", "output_ref", "evaluator_1", "adjudication_notes"]
    rows = [
        {"case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL", "trial": "1", "score_0_2": "", "critical_error": "", "output_ref": "", "evaluator_1": "", "adjudication_notes": ""},
        {"case_id": "TE50-02", "language": "en", "condition": "BASE_MODEL", "trial": "1", "score_0_2": "2", "critical_error": "false", "output_ref": "outputs/TE50-02.txt", "evaluator_1": "reviewer", "adjudication_notes": "Meets the rubric."},
    ]
    write_csv(path, headers, rows)
    data = load_adjudicated_results(path)
    summary = summarize_results(data)
    all_row = next(r for r in summary if r["category"] == "ALL_CATEGORIES")
    assert all_row["run_slots"] == 2
    assert all_row["scored_runs"] == 1
    assert all_row["mean_score_0_2"] == 2.0


def test_result_loader_rejects_negative_cost(tmp_path: Path) -> None:
    path = tmp_path / "results.csv"
    headers = ["case_id", "language", "condition", "trial", "score_0_2", "critical_error", "cost_usd"]
    row = {"case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL", "trial": "1", "score_0_2": "2", "critical_error": "false", "cost_usd": "-0.01"}
    write_csv(path, headers, [row])
    with pytest.raises(TEValidationError, match="cannot be negative"):
        load_adjudicated_results(path)


def test_result_loader_rejects_incomplete_verification_counts(tmp_path: Path) -> None:
    path = tmp_path / "results.csv"
    headers = ["case_id", "language", "condition", "trial", "score_0_2", "critical_error", "verification_claims_checked"]
    row = {"case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL", "trial": "1", "score_0_2": "2", "critical_error": "false", "verification_claims_checked": "1"}
    write_csv(path, headers, [row])
    with pytest.raises(TEValidationError, match="supply both verification counts"):
        load_adjudicated_results(path)


def test_jsonl_validation_reports_physical_line_numbers(tmp_path: Path) -> None:
    path = tmp_path / "runs.jsonl"
    path.write_text("\n{\"schema_version\":\"wrong\"}\n", encoding="utf-8")
    issues = validate_jsonl(path, "run")
    assert issues and issues[0].line == 2


def test_matrix_validator_rejects_extra_csv_fields(tmp_path: Path) -> None:
    path = tmp_path / "matrix.csv"
    path.write_text("case_id,language,condition,trial\nTE50-01,en,BASE_MODEL,1,EXTRA\n", encoding="utf-8")
    issues = validate_matrix_csv(path)
    assert any(issue.code == "MALFORMED_ROW" for issue in issues)


def test_scored_result_requires_explicit_critical_error_flag(tmp_path: Path) -> None:
    path = tmp_path / "results.csv"
    headers = ["case_id", "language", "condition", "trial", "score_0_2", "critical_error"]
    row = {"case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL", "trial": "1", "score_0_2": "2", "critical_error": ""}
    write_csv(path, headers, [row])
    with pytest.raises(TEValidationError, match="critical_error true or false"):
        load_adjudicated_results(path)


def test_jsonl_rejects_duplicate_object_keys(tmp_path: Path) -> None:
    path = tmp_path / "duplicate.jsonl"
    path.write_text('{"schema_version":"1.0.0","schema_version":"2.0.0"}\n', encoding="utf-8")
    with pytest.raises(TEValidationError, match="duplicate JSON object key"):
        from truth_engine.validators import read_jsonl
        read_jsonl(path)


def test_jsonl_rejects_non_standard_nan_values(tmp_path: Path) -> None:
    path = tmp_path / "nan.jsonl"
    path.write_text('{"value":NaN}\n', encoding="utf-8")
    with pytest.raises(TEValidationError, match="non-standard JSON numeric constant"):
        from truth_engine.validators import read_jsonl
        read_jsonl(path)


def test_matrix_validator_checks_complete_cartesian_coverage(tmp_path: Path) -> None:
    path = tmp_path / "matrix.csv"
    headers = ["case_id", "language", "condition", "trial"]
    rows = [
        {"case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL", "trial": "1"},
        {"case_id": "TE50-01", "language": "en", "condition": "V4_0", "trial": "1"},
        {"case_id": "TE50-02", "language": "en", "condition": "BASE_MODEL", "trial": "1"},
    ]
    write_csv(path, headers, rows)
    issues = validate_matrix_csv(
        path,
        expected_conditions={"BASE_MODEL", "V4_0"},
        expected_case_ids={"TE50-01", "TE50-02"},
        expected_languages={"en"},
        expected_trials={1},
    )
    assert any(issue.code == "MATRIX_CARTESIAN_COVERAGE_MISMATCH" for issue in issues)


def test_scored_result_requires_evaluator_rationale_and_output_reference(tmp_path: Path) -> None:
    path = tmp_path / "results.csv"
    headers = [
        "case_id", "language", "condition", "trial", "score_0_2",
        "critical_error", "output_ref", "evaluator_1", "adjudication_notes",
    ]
    row = {
        "case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL",
        "trial": "1", "score_0_2": "2", "critical_error": "false",
        "output_ref": "outputs/TE50-01.txt", "evaluator_1": "reviewer-1",
        "adjudication_notes": "Meets all pre-registered criteria.",
    }
    write_csv(path, headers, [row])
    loaded = load_adjudicated_results(path)
    assert loaded[0]["evaluator_ids"] == ["reviewer-1"]
    assert loaded[0]["rationale"] == "Meets all pre-registered criteria."


def test_scored_result_without_evaluator_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "results.csv"
    headers = ["case_id", "language", "condition", "trial", "score_0_2", "critical_error"]
    row = {
        "case_id": "TE50-01", "language": "en", "condition": "BASE_MODEL",
        "trial": "1", "score_0_2": "2", "critical_error": "false",
    }
    write_csv(path, headers, [row])
    with pytest.raises(TEValidationError, match="evaluator_1 or evaluator_2"):
        load_adjudicated_results(path)


def test_matrix_validator_rejects_invalid_case_id_and_language(tmp_path: Path) -> None:
    path = tmp_path / "matrix.csv"
    headers = ["case_id", "language", "condition", "trial"]
    rows = [
        {"case_id": "CASE-1", "language": "en", "condition": "BASE_MODEL", "trial": "1"},
        {"case_id": "TE50-02", "language": "ar", "condition": "BASE_MODEL", "trial": "1"},
    ]
    write_csv(path, headers, rows)
    issues = validate_matrix_csv(path)
    assert {issue.code for issue in issues} == {"INVALID_CASE_ID", "UNSUPPORTED_LANGUAGE"}


def test_matrix_validator_rejects_unknown_condition(tmp_path: Path) -> None:
    path = tmp_path / "matrix.csv"
    headers = ["case_id", "language", "condition", "trial"]
    row = {"case_id": "TE50-01", "language": "en", "condition": "UNKNOWN", "trial": "1"}
    write_csv(path, headers, [row])
    issues = validate_matrix_csv(path)
    assert any(issue.code == "INVALID_CONDITION" for issue in issues)


def test_summary_csv_escapes_formula_injection_and_rejects_symlink(tmp_path: Path) -> None:
    import csv
    from truth_engine.validators import write_summary_csv, TEValidationError

    output = tmp_path / "summary.csv"
    rows = [{
        "condition": "BASE_MODEL",
        "language": "en",
        "category": "=HYPERLINK('https://example.invalid','click')",
        "run_slots": 1,
    }]
    write_summary_csv(output, rows)
    with output.open(encoding="utf-8", newline="") as handle:
        saved = next(csv.DictReader(handle))
    assert saved["category"].startswith("'=")

    target = tmp_path / "target.csv"
    target.write_text("original", encoding="utf-8")
    link = tmp_path / "linked.csv"
    link.symlink_to(target)
    with pytest.raises(TEValidationError, match="symbolic link"):
        write_summary_csv(link, rows)