"""Unit tests for the FastAPI Pydantic request contracts."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from pydantic import ValidationError

from backend.app.schemas import TicketClassificationRequest


def test_valid_request_parses():
    req = TicketClassificationRequest(raw_text="My account was locked after too many attempts.")
    assert "locked" in req.raw_text


def test_blank_text_is_rejected():
    with pytest.raises(ValidationError):
        TicketClassificationRequest(raw_text="   ")


def test_too_short_text_is_rejected():
    with pytest.raises(ValidationError):
        TicketClassificationRequest(raw_text="hi")


def test_non_string_input_is_rejected_under_strict_mode():
    with pytest.raises(ValidationError):
        TicketClassificationRequest(raw_text=12345)


def test_extra_fields_are_forbidden():
    with pytest.raises(ValidationError):
        TicketClassificationRequest(raw_text="A valid ticket body here.", unknown_field=1)
