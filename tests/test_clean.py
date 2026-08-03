"""
Unit tests for the ticket text cleaning pipeline. Uses small, hand-built
strings (not the generated dataset) so failures point precisely at the
cleaning logic rather than at data-generation randomness.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from orchestration.pipeline.clean import clean_ticket_text, clean_tickets


def test_html_tags_and_entities_are_stripped():
    result = clean_ticket_text("<div>My account was <b>hacked</b>&nbsp;today!</div>")
    assert "<" not in result["cleaned_text"]
    assert result["had_html"] is True
    assert "hacked" in result["cleaned_text"]


def test_boilerplate_signature_is_removed():
    result = clean_ticket_text("I need help with billing.\n\nSent from my iPhone")
    assert "iphone" not in result["cleaned_text"]
    assert result["had_boilerplate"] is True


def test_typos_are_normalized():
    result = clean_ticket_text("I recieved a charge I dont recognize")
    assert "received" in result["cleaned_text"]
    assert "don't" in result["cleaned_text"] or "dont" not in result["cleaned_text"].split()


def test_non_ascii_ratio_is_computed_for_multilingual_text():
    result = clean_ticket_text("Please help urgently. Por favor ayuda lo antes posible.")
    assert result["non_ascii_ratio"] >= 0.0
    assert result["token_count"] > 0


def test_clean_tickets_drops_rows_below_minimum_length():
    df = pd.DataFrame({
        "ticket_id": ["T1", "T2"],
        "created_at": pd.to_datetime(["2024-01-01", "2024-01-02"]),
        "customer_name": ["A", "B"],
        "channel": ["email", "email"],
        "priority": ["LOW", "LOW"],
        "raw_text": ["ok", "This is a real ticket with enough content to survive cleaning."],
        "category": ["General Feedback", "General Feedback"],
    })

    cleaned, report = clean_tickets(df, min_cleaned_text_length=8)

    assert len(cleaned) == 1
    assert report.tickets_dropped_too_short == 1
    assert report.total_tickets == 2
