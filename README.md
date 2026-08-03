# Enterprise Customer Support Ticket NLP Triage Engine

An end-to-end, open-source MLOps reference project: synthetic messy support
tickets, a pandas cleaning/tokenizing pipeline, a TF-IDF + scikit-learn
classifier tracked and registered in MLflow, a FastAPI serving layer, a
Streamlit analyst console, and a full local observability stack (Prometheus,
Grafana, Evidently AI) orchestrated end-to-end by Airflow -- all running in
Docker, with no paid cloud services required.

See `docs/Complete_AI_Driven_NLP_Project_Manual.docx` for the full
AI-assisted build manual (setup, business/mathematical problem statement,
milestone-driven curriculum, prompt compendium, deployment playbook, and the
real-time operational playbook).

## Quickstart

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

python data/generate_tickets.py
python orchestration/pipeline/run_pipeline.py

docker compose up --build -d

# Train inside the trainer container (not your local venv) -- MLflow records
# an OS-specific artifact path, and a model logged from a Windows host will
# fail to load from the Linux backend container.
docker compose run --rm trainer /opt/airflow/project/training/src/train.py
```

| Service          | URL                          | Credentials    |
|------------------|-------------------------------|----------------|
| FastAPI backend  | http://localhost:8001/docs   | -              |
| Streamlit UI     | http://localhost:8502        | -              |
| MLflow           | http://localhost:5001        | -              |
| Airflow          | http://localhost:8081        | admin / admin  |
| Prometheus       | http://localhost:9091        | -              |
| Grafana          | http://localhost:3001         | admin / admin  |
| Evidently AI     | http://localhost:8086         | -              |

Host ports above are deliberately shifted from each tool's usual default
(5000->5001, 8000->8001, etc.) so this stack can run side-by-side with
another project's docker-compose stack without a port clash. Only the
host-facing side changes -- see the comment in `docker-compose.yml`.

## Layout

```
data/                synthetic ticket generator + raw/processed datasets
orchestration/       pandas ingest/clean/validate pipeline + Airflow DAG
training/            TF-IDF + scikit-learn training, MLflow logging/registration
backend/              FastAPI classification service
frontend/             Streamlit analyst console
monitoring/           Prometheus, Grafana, Evidently AI configs/scripts
docker/               Dockerfiles + docker-compose.yml
config/               shared settings (config/settings.py)
tests/                pytest unit tests
ci_cd/                GitHub Actions workflow
docs/                 project manual
```
