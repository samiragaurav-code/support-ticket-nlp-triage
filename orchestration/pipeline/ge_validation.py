"""
Great Expectations deep-dive: builds a persistent Expectation Suite against
the cleaned ticket dataset and renders human-readable Data Docs.

This is intentionally separate from `validate.py` (the fast blocking gate
used inline in the pipeline). Great Expectations is heavier and produces
browsable HTML documentation of the data contract -- exactly the artifact a
data governance or compliance reviewer would ask for -- so it is run as a
periodic quality-review step rather than on every pipeline execution.

Run directly:
    python orchestration/pipeline/ge_validation.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import great_expectations as gx
import pandas as pd

from config.settings import settings

GE_PROJECT_ROOT = Path(__file__).resolve().parents[2]
SUITE_NAME = "support_ticket_clean_suite"


def build_context() -> gx.data_context.AbstractDataContext:
    return gx.get_context(mode="file", project_root_dir=str(GE_PROJECT_ROOT))


def build_or_update_suite(context) -> gx.ExpectationSuite:
    try:
        suite = context.suites.get(SUITE_NAME)
        suite.expectations = []
    except gx.exceptions.DataContextError:
        suite = context.suites.add(gx.ExpectationSuite(name=SUITE_NAME))

    expectations = [
        gx.expectations.ExpectColumnValuesToNotBeNull(column="cleaned_text"),
        gx.expectations.ExpectColumnValuesToNotBeNull(column="category"),
        gx.expectations.ExpectColumnValueLengthsToBeBetween(
            column="cleaned_text", min_value=settings.min_cleaned_text_length,
        ),
        gx.expectations.ExpectColumnValuesToBeInSet(
            column="category", value_set=settings.expected_categories,
        ),
        gx.expectations.ExpectColumnValuesToBeUnique(column="ticket_id"),
        gx.expectations.ExpectColumnValuesToBeBetween(
            column="token_count", min_value=1, max_value=2000,
        ),
    ]
    for expectation in expectations:
        suite.add_expectation(expectation)

    return suite


def run_validation(clean_parquet_path: Path) -> bool:
    if not clean_parquet_path.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at {clean_parquet_path}. "
            "Run orchestration/pipeline/run_pipeline.py first."
        )

    df = pd.read_parquet(clean_parquet_path)

    context = build_context()
    suite = build_or_update_suite(context)

    data_source = context.data_sources.add_pandas(name="support_ticket_pandas_source")
    data_asset = data_source.add_dataframe_asset(name="support_ticket_clean")
    batch_definition = data_asset.add_batch_definition_whole_dataframe("full_clean_dataset")
    batch = batch_definition.get_batch(batch_parameters={"dataframe": df})

    result = batch.validate(suite)

    context.build_data_docs()

    print("=" * 72)
    print("GREAT EXPECTATIONS VALIDATION RESULT")
    print("=" * 72)
    print(f"Suite            : {SUITE_NAME}")
    print(f"Rows validated   : {len(df)}")
    print(f"Overall success  : {result.success}")
    for r in result.results:
        expectation_type = r.expectation_config.type
        status = "PASS" if r.success else "FAIL"
        print(f"  [{status}] {expectation_type}")
    print(f"Data Docs written to: {GE_PROJECT_ROOT / 'great_expectations' / 'uncommitted' / 'data_docs'}")
    print("=" * 72)

    return bool(result.success)


if __name__ == "__main__":
    success = run_validation(settings.processed_data_path)
    sys.exit(0 if success else 1)
