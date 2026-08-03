"""
Shared feature-building helpers for the ticket triage classifier.

Kept deliberately small: the only "feature engineering" this project needs
is a consistent TF-IDF vectorizer configuration and a stratified train/test
split, both of which must be identical between the two candidate models
trained in `train.py` so their evaluation metrics are directly comparable.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split

TEXT_COLUMN = "cleaned_text"
LABEL_COLUMN = "category"


def load_training_frame(clean_parquet_path: Path) -> pd.DataFrame:
    if not clean_parquet_path.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at {clean_parquet_path}. "
            "Run orchestration/pipeline/run_pipeline.py first."
        )
    df = pd.read_parquet(clean_parquet_path)
    return df[[TEXT_COLUMN, LABEL_COLUMN]].dropna().reset_index(drop=True)


def split_train_test(
    df: pd.DataFrame, test_size: float, random_state: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    train_df, test_df = train_test_split(
        df,
        test_size=test_size,
        random_state=random_state,
        stratify=df[LABEL_COLUMN],
    )
    return train_df.reset_index(drop=True), test_df.reset_index(drop=True)


def build_tfidf_vectorizer(max_features: int) -> TfidfVectorizer:
    return TfidfVectorizer(
        max_features=max_features,
        ngram_range=(1, 2),
        min_df=2,
        sublinear_tf=True,
        stop_words="english",
    )
