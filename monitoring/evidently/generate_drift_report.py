"""
Text drift monitoring: compares an early "reference" window of cleaned
tickets against the most recent "current" window using Evidently AI, and
writes an HTML drift report.

Rather than diffing raw strings (which Evidently cannot compare
statistically), this compares the *text descriptor columns* the cleaning
pipeline already computes per ticket (orchestration/pipeline/clean.py):
token_count, non_ascii_ratio, had_html, had_boilerplate, plus the category
label distribution. This is the standard way to monitor drift over
unstructured text in production -- track statistics derived from the text,
not the text itself.

Because the synthetic generator raises the probability of mixed-in
Spanish/French phrases as `created_at` gets later (see
data/generate_tickets.py's `multilingual_prob` ramp), the reference window is
deliberately drawn from the *earliest* tickets and the current window from
the *most recent* ones -- so `non_ascii_ratio` should reliably show up as
drifted. That is the whole pedagogical point: this is what a monitoring
system catching a real vocabulary/language shift looks like.

Run directly:
    python monitoring/evidently/generate_drift_report.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset

from config.settings import settings

REPORT_DIR = Path(__file__).resolve().parent / "reports"
DESCRIPTOR_COLUMNS = ["token_count", "non_ascii_ratio", "had_html", "had_boilerplate", "category"]


def build_reference_and_current(
    df: pd.DataFrame, window_size: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    ordered = df.sort_values("created_at")
    reference = ordered.iloc[:window_size][DESCRIPTOR_COLUMNS]
    current = ordered.iloc[-window_size:][DESCRIPTOR_COLUMNS]
    return reference, current


def run(window_size: int) -> Path:
    if not settings.processed_data_path.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at {settings.processed_data_path}. "
            "Run orchestration/pipeline/run_pipeline.py first."
        )

    df = pd.read_parquet(settings.processed_data_path)
    window_size = min(window_size, len(df) // 2) or len(df)
    reference, current = build_reference_and_current(df, window_size)

    report = Report([DataDriftPreset()])
    snapshot = report.run(current_data=current, reference_data=reference)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = REPORT_DIR / "drift_report_support_tickets.html"
    snapshot.save_html(str(output_path))

    print("=" * 72)
    print("EVIDENTLY TEXT-DESCRIPTOR DRIFT REPORT")
    print("=" * 72)
    print(f"Reference window : earliest {window_size} cleaned tickets")
    print(f"Current window   : most recent {window_size} cleaned tickets")
    print(f"Descriptors      : {DESCRIPTOR_COLUMNS}")
    print(f"Report written to: {output_path}")
    print("=" * 72)

    return output_path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window-size", type=int, default=1000)
    args = parser.parse_args()

    run(args.window_size)
