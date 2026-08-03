"""
Ingestion stage: read the raw, messy support-ticket CSV produced by
data/generate_tickets.py into a typed pandas DataFrame. No cleaning happens
here -- this stage is only responsible for schema enforcement at the
boundary of the system.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

RAW_SCHEMA = {
    "ticket_id": "string",
    "created_at": "datetime64[ns]",
    "customer_name": "string",
    "channel": "string",
    "priority": "string",
    "raw_text": "string",
    "category": "string",
}


def read_raw_tickets(path: str | Path) -> pd.DataFrame:
    """Load the raw CSV and enforce column types. Does not drop or fix anything."""

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Raw ticket file not found at {path}. "
            "Run `python data/generate_tickets.py` first."
        )

    df = pd.read_csv(path, dtype="string", keep_default_na=False, na_values=[""])
    df["created_at"] = pd.to_datetime(df["created_at"])

    missing_cols = set(RAW_SCHEMA) - set(df.columns)
    if missing_cols:
        raise ValueError(f"Raw ticket file is missing expected columns: {missing_cols}")

    return df[list(RAW_SCHEMA.keys())].reset_index(drop=True)
