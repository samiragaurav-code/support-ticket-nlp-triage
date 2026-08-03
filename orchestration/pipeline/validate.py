"""
Validation stage: a fast, dependency-light data contract gate that runs on
every pipeline execution (Airflow task, local run, CI) and fails loudly if
the cleaned ticket dataset breaks its contract.

This is deliberately implemented in pure pandas rather than a heavyweight
framework so it can run in milliseconds as a blocking gate. The dedicated
Great Expectations suite in `orchestration/pipeline/ge_validation.py` is the
deeper, human-readable data-docs counterpart used for periodic data quality
review rather than as an inline blocking check.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class ValidationResult:
    passed: bool
    checks: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"passed": self.passed, "checks": self.checks}


def _check(results: list[dict], name: str, condition: bool, detail: str) -> None:
    results.append({"check": name, "passed": bool(condition), "detail": detail})


def validate_clean_tickets(
    df: pd.DataFrame,
    expected_categories: list[str],
    min_cleaned_text_length: int,
) -> ValidationResult:
    checks: list[dict] = []

    required_cols = {
        "ticket_id", "created_at", "cleaned_text", "token_count", "category",
    }
    _check(
        checks, "required_columns_present",
        required_cols.issubset(set(df.columns)),
        f"missing: {required_cols - set(df.columns)}",
    )

    null_counts = df[["cleaned_text", "category"]].isna().sum()
    _check(
        checks, "no_nulls_in_core_columns",
        bool((null_counts == 0).all()),
        f"null counts: {null_counts.to_dict()}",
    )

    actual_categories = set(df["category"].dropna().unique().tolist())
    _check(
        checks, "categories_match_expected",
        actual_categories.issubset(set(expected_categories)),
        f"expected subset of {sorted(expected_categories)}, found {sorted(actual_categories)}",
    )

    too_short = int((df["cleaned_text"].str.len() < min_cleaned_text_length).sum())
    _check(
        checks, "cleaned_text_meets_minimum_length",
        too_short == 0,
        f"{too_short} rows shorter than {min_cleaned_text_length} chars after cleaning",
    )

    dupes = int(df["ticket_id"].duplicated().sum())
    _check(checks, "ticket_id_is_unique", dupes == 0, f"duplicate ticket_id count: {dupes}")

    min_class_count = int(df["category"].value_counts().min()) if len(df) else 0
    _check(
        checks, "every_category_has_minimum_support",
        min_class_count >= 20,
        f"smallest category has {min_class_count} rows (need >= 20 to train/test split reliably)",
    )

    passed = all(c["passed"] for c in checks)
    return ValidationResult(passed=passed, checks=checks)
