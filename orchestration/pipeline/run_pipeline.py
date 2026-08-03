"""
End-to-end orchestration entry point: ingest -> clean -> validate -> persist.

This is the single script Airflow's PythonOperator (or a plain cron job, or a
developer's terminal) calls to turn the raw messy ticket CSV into a
trustworthy, versioned, analysis-ready dataset. It intentionally has no CLI
flags beyond --raw-path/--output-path so it behaves identically whether
triggered by a human or by the scheduler.

Run directly:
    python orchestration/pipeline/run_pipeline.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from orchestration.pipeline.clean import clean_tickets
from orchestration.pipeline.ingest import read_raw_tickets
from orchestration.pipeline.validate import validate_clean_tickets
from config.settings import settings


class PipelineValidationError(RuntimeError):
    """Raised when the cleaned dataset fails its data contract."""


def run(raw_path: Path, output_path: Path, report_path: Path) -> None:
    print(f"[1/4] Ingesting raw tickets from {raw_path}")
    raw_df = read_raw_tickets(raw_path)
    print(f"      -> {len(raw_df)} raw rows across {raw_df['category'].nunique()} categories")

    print("[2/4] Cleaning: stripping HTML/boilerplate, normalizing typos, tokenizing")
    clean_df, cleaning_report = clean_tickets(
        raw_df, min_cleaned_text_length=settings.min_cleaned_text_length,
    )
    print(f"      -> {cleaning_report.tickets_with_html} tickets had HTML noise, "
          f"{cleaning_report.tickets_with_boilerplate} had boilerplate, "
          f"{cleaning_report.tickets_dropped_too_short} dropped as too short")

    print("[3/4] Validating cleaned dataset against data contract")
    validation_result = validate_clean_tickets(
        clean_df,
        expected_categories=settings.expected_categories,
        min_cleaned_text_length=settings.min_cleaned_text_length,
    )
    for check in validation_result.checks:
        status = "PASS" if check["passed"] else "FAIL"
        print(f"      [{status}] {check['check']}: {check['detail']}")

    if not validation_result.passed:
        raise PipelineValidationError(
            "Cleaned dataset failed the data contract -- refusing to publish. "
            "See failed checks above."
        )

    print(f"[4/4] Writing cleaned dataset to {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_parquet(output_path, index=False)

    report_path.parent.mkdir(parents=True, exist_ok=True)
    full_report = {
        "cleaning": cleaning_report.as_dict(),
        "validation": validation_result.as_dict(),
    }
    report_path.write_text(json.dumps(full_report, indent=2, default=str))

    print("Pipeline completed successfully.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-path", default=str(settings.raw_data_path))
    parser.add_argument("--output-path", default=str(settings.processed_data_path))
    parser.add_argument("--report-path", default=str(settings.cleaning_report_path))
    args = parser.parse_args()

    run(Path(args.raw_path), Path(args.output_path), Path(args.report_path))


if __name__ == "__main__":
    main()
