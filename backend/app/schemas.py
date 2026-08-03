"""
Pydantic request/response contracts for the ticket triage API.

`strict=True` is set deliberately: this endpoint feeds an automated queue
router, so a client accidentally sending a number where raw ticket text is
expected should be rejected outright, not silently coerced into a string.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Category = Literal[
    "Fraud Alert",
    "Billing Dispute",
    "Account Lockout",
    "General Feedback",
    "Technical Support",
    "Shipping Delay",
]


class TicketClassificationRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    raw_text: str = Field(
        ..., min_length=3, max_length=10_000,
        description="Raw, uncleaned ticket text exactly as submitted by the customer",
    )

    @field_validator("raw_text")
    @classmethod
    def _reject_blank_after_strip(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("raw_text cannot be blank or whitespace-only")
        return value


class CategoryProbability(BaseModel):
    category: Category
    probability: float


class TicketClassificationResponse(BaseModel):
    predicted_category: Category
    confidence: float
    probabilities: list[CategoryProbability]
    cleaned_text: str
    model_family: str
    model_version: str


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    model_loaded: bool
    mlflow_tracking_uri: str
