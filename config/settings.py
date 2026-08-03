"""
Centralized configuration for the Enterprise Customer Support Ticket NLP
Triage Engine.

Every service (orchestration pipeline, training job, FastAPI backend,
Streamlit frontend) imports its settings from here instead of hardcoding
paths, URIs, or thresholds. Values can be overridden via environment
variables or a local .env file (see .env.example).
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), extra="ignore")

    # --- Paths ---
    raw_data_path: Path = PROJECT_ROOT / "data" / "raw" / "support_tickets_raw.csv"
    processed_data_path: Path = PROJECT_ROOT / "data" / "processed" / "support_tickets_clean.parquet"
    cleaning_report_path: Path = PROJECT_ROOT / "data" / "processed" / "cleaning_report.json"

    # --- MLflow ---
    mlflow_tracking_uri: str = "http://localhost:5000"
    mlflow_experiment_name: str = "support_ticket_nlp_triage"
    mlflow_registered_model_name: str = "support_ticket_triage_classifier"

    # --- Data contract ---
    expected_categories: list[str] = [
        "Fraud Alert",
        "Billing Dispute",
        "Account Lockout",
        "General Feedback",
        "Technical Support",
        "Shipping Delay",
    ]
    min_cleaned_text_length: int = 8
    max_raw_text_length: int = 10_000

    # --- Backend API ---
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    # --- Frontend ---
    backend_base_url: str = "http://localhost:8000"

    # --- Training ---
    tfidf_max_features: int = 20_000
    test_size: float = 0.2
    random_state: int = 42


settings = Settings()
