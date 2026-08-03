"""
Training stage: fits two candidate TF-IDF + classifier pipelines on the
cleaned ticket text, evaluates them on a held-out stratified split, and logs
everything -- parameters, metrics, the fitted sklearn pipeline itself -- to
the local MLflow tracking server, then promotes the stronger candidate to
the "champion" alias in the Model Registry.

Two candidates are trained so students can see a concrete, numeric argument
for why one model beat the other, rather than being told to trust a single
black box:

    1. Multinomial Naive Bayes -- the standard fast baseline for bag-of-words
       text classification, and a fair yardstick every triage model must beat.
    2. Logistic Regression (multinomial, L2) -- the "real" candidate: still
       cheap enough to retrain on a laptop, but consistently stronger than
       Naive Bayes on TF-IDF features because it can weigh discriminative
       n-grams instead of assuming feature independence.

Both candidates share one TfidfVectorizer configuration (training/src/features.py)
so the comparison isolates the classifier choice, not the feature extraction.

Run directly:
    python training/src/train.py
    python training/src/train.py --test-size 0.25
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from config.settings import settings
from training.src.features import (
    LABEL_COLUMN,
    TEXT_COLUMN,
    build_tfidf_vectorizer,
    load_training_frame,
    split_train_test,
)

PIP_REQUIREMENTS = ["scikit-learn", "pandas", "numpy"]


def evaluate(y_true: pd.Series, y_pred) -> dict:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro")),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted")),
        "macro_precision": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
    }


def train_naive_bayes_baseline(max_features: int) -> tuple[Pipeline, dict]:
    pipeline = Pipeline([
        ("tfidf", build_tfidf_vectorizer(max_features)),
        ("clf", MultinomialNB(alpha=0.3)),
    ])
    params = {"model_family": "multinomial_naive_bayes", "alpha": 0.3, "max_features": max_features}
    return pipeline, params


def train_logistic_regression(max_features: int, random_state: int) -> tuple[Pipeline, dict]:
    pipeline = Pipeline([
        ("tfidf", build_tfidf_vectorizer(max_features)),
        ("clf", LogisticRegression(
            max_iter=1000, C=4.0, class_weight="balanced", random_state=random_state,
        )),
    ])
    params = {
        "model_family": "logistic_regression", "C": 4.0, "class_weight": "balanced",
        "max_iter": 1000, "max_features": max_features,
    }
    return pipeline, params


def train_and_log_candidate(
    name: str, pipeline: Pipeline, params: dict,
    train_df: pd.DataFrame, test_df: pd.DataFrame,
) -> tuple[str, dict, str]:
    with mlflow.start_run(run_name=name, nested=True):
        pipeline.fit(train_df[TEXT_COLUMN], train_df[LABEL_COLUMN])
        y_pred = pipeline.predict(test_df[TEXT_COLUMN])
        metrics = evaluate(test_df[LABEL_COLUMN], y_pred)

        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        mlflow.set_tag("model_family", params["model_family"])

        signature = mlflow.models.infer_signature(
            train_df[[TEXT_COLUMN]].iloc[:5],
            pd.Series(pipeline.predict(train_df[TEXT_COLUMN].iloc[:5]), name=LABEL_COLUMN).to_frame(),
        )
        model_info = mlflow.sklearn.log_model(
            sk_model=pipeline,
            artifact_path="model",
            pip_requirements=PIP_REQUIREMENTS,
            signature=signature,
        )

        print(f"  [{name}] accuracy={metrics['accuracy']:.3f}  macro_f1={metrics['macro_f1']:.3f}  "
              f"weighted_f1={metrics['weighted_f1']:.3f}")

    return params["model_family"], metrics, model_info.model_uri


def train(clean_path: Path, test_size: float, random_state: int, max_features: int) -> None:
    df = load_training_frame(clean_path)
    train_df, test_df = split_train_test(df, test_size=test_size, random_state=random_state)

    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    mlflow.set_experiment(settings.mlflow_experiment_name)
    client = mlflow.MlflowClient()

    print("=" * 72)
    print("TRAINING support ticket triage classifiers")
    print(f"MLflow tracking URI: {settings.mlflow_tracking_uri}")
    print(f"Train rows: {len(train_df)}  Test rows: {len(test_df)}  "
          f"Categories: {sorted(df[LABEL_COLUMN].unique())}")
    print("=" * 72)

    candidate_results = []

    with mlflow.start_run(run_name="triage_classifier_parent") as parent_run:
        mlflow.log_param("test_size", test_size)
        mlflow.log_param("train_rows", len(train_df))
        mlflow.log_param("test_rows", len(test_df))

        nb_pipeline, nb_params = train_naive_bayes_baseline(max_features)
        candidate_results.append(train_and_log_candidate(
            "naive_bayes_baseline", nb_pipeline, nb_params, train_df, test_df,
        ))

        lr_pipeline, lr_params = train_logistic_regression(max_features, random_state)
        candidate_results.append(train_and_log_candidate(
            "logistic_regression_candidate", lr_pipeline, lr_params, train_df, test_df,
        ))

        best_name, best_metrics, best_uri = max(candidate_results, key=lambda r: r[1]["macro_f1"])
        mlflow.set_tag("champion_model_family", best_name)
        mlflow.log_metric("champion_macro_f1", best_metrics["macro_f1"])

    registered = mlflow.register_model(model_uri=best_uri, name=settings.mlflow_registered_model_name)
    client.set_registered_model_alias(
        settings.mlflow_registered_model_name, "champion", registered.version,
    )
    client.set_model_version_tag(
        settings.mlflow_registered_model_name, registered.version, "model_family", best_name,
    )
    client.set_model_version_tag(
        settings.mlflow_registered_model_name, registered.version,
        "champion_macro_f1", f"{best_metrics['macro_f1']:.4f}",
    )

    print("=" * 72)
    print(f"Champion: {best_name}  macro_f1={best_metrics['macro_f1']:.3f}  "
          f"registered as '{settings.mlflow_registered_model_name}' v{registered.version}")
    print("=" * 72)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clean-path", default=str(settings.processed_data_path))
    parser.add_argument("--test-size", type=float, default=settings.test_size)
    parser.add_argument("--random-state", type=int, default=settings.random_state)
    parser.add_argument("--max-features", type=int, default=settings.tfidf_max_features)
    args = parser.parse_args()

    train(Path(args.clean_path), args.test_size, args.random_state, args.max_features)


if __name__ == "__main__":
    main()
