"""Unit tests for the pandas data-contract validation gate."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from orchestration.pipeline.validate import validate_clean_tickets

EXPECTED_CATEGORIES = ["Fraud Alert", "Billing Dispute", "Account Lockout"]


def _make_clean_frame(categories: list[str], n_per_category: int = 25) -> pd.DataFrame:
    rows = []
    for i, cat in enumerate(categories):
        for j in range(n_per_category):
            rows.append({
                "ticket_id": f"TCK-{i}-{j}",
                "created_at": pd.Timestamp("2024-01-01"),
                "cleaned_text": "this is a valid cleaned ticket body with enough tokens",
                "token_count": 10,
                "category": cat,
            })
    return pd.DataFrame(rows)


def test_valid_dataset_passes():
    df = _make_clean_frame(EXPECTED_CATEGORIES)
    result = validate_clean_tickets(df, expected_categories=EXPECTED_CATEGORIES, min_cleaned_text_length=8)
    assert result.passed is True


def test_unexpected_category_fails():
    df = _make_clean_frame(EXPECTED_CATEGORIES + ["Made Up Category"])
    result = validate_clean_tickets(df, expected_categories=EXPECTED_CATEGORIES, min_cleaned_text_length=8)
    assert result.passed is False


def test_duplicate_ticket_id_fails():
    df = _make_clean_frame(EXPECTED_CATEGORIES)
    df.loc[1, "ticket_id"] = df.loc[0, "ticket_id"]
    result = validate_clean_tickets(df, expected_categories=EXPECTED_CATEGORIES, min_cleaned_text_length=8)
    assert result.passed is False


def test_too_short_cleaned_text_fails():
    df = _make_clean_frame(EXPECTED_CATEGORIES)
    df.loc[0, "cleaned_text"] = "hi"
    result = validate_clean_tickets(df, expected_categories=EXPECTED_CATEGORIES, min_cleaned_text_length=8)
    assert result.passed is False
