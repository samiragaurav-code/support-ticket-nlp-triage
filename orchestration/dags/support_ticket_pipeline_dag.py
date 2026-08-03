"""
Airflow DAG: the production triage-refresh cycle for the Enterprise Customer
Support Ticket NLP Triage Engine.

    ingest_clean_validate  ->  train_and_register  ->  generate_drift_report  ->  reload_backend_models

Each task shells out to the project's own scripts rather than importing
project code into Airflow's process -- this is deliberate: it is exactly how
these scripts are run by a developer at the terminal (see the deployment
guide), so "it works under Airflow" and "it works locally" are the same code
path, not two implementations that can drift apart.

The project directory is bind-mounted into the Airflow containers at
/opt/airflow/project (see docker-compose.yml), and the same custom image
(docker/Dockerfile.airflow) has the pipeline's Python dependencies installed
via requirements-pipeline.txt.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT_DIR = "/opt/airflow/project"
PYTHON = "python"

default_args = {
    "owner": "support-ops",
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="support_ticket_nlp_triage_pipeline",
    description="Ingest -> clean -> validate -> train -> register -> monitor drift",
    default_args=default_args,
    start_date=datetime(2024, 1, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    tags=["support-tickets", "nlp", "mlops-course"],
) as dag:

    ingest_clean_validate = BashOperator(
        task_id="ingest_clean_validate",
        bash_command=f"cd {PROJECT_DIR} && {PYTHON} orchestration/pipeline/run_pipeline.py",
    )

    train_and_register = BashOperator(
        task_id="train_and_register",
        bash_command=f"cd {PROJECT_DIR} && {PYTHON} training/src/train.py",
        env={"MLFLOW_TRACKING_URI": "http://mlflow:5000"},
        append_env=True,
    )

    generate_drift_report = BashOperator(
        task_id="generate_drift_report",
        bash_command=(
            f"cd {PROJECT_DIR} && {PYTHON} monitoring/evidently/generate_drift_report.py"
        ),
    )

    reload_backend_models = BashOperator(
        task_id="reload_backend_models",
        bash_command=(
            f"{PYTHON} -c "
            "\"import requests; r = requests.post('http://backend:8000/admin/reload', timeout=30); "
            "r.raise_for_status(); print(r.json())\""
        ),
    )

    ingest_clean_validate >> train_and_register >> generate_drift_report >> reload_backend_models
