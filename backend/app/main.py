"""
FastAPI serving layer for the Enterprise Customer Support Ticket NLP Triage
Engine.

Responsibilities kept deliberately narrow:
    - Load the "champion" model from the MLflow Model Registry.
    - Validate every inbound request against a strict Pydantic contract.
    - Run inbound raw ticket text through the *exact same* cleaning function
      the training pipeline uses (orchestration.pipeline.clean.clean_ticket_text)
      before handing it to the model -- this is the single most important
      correctness guarantee in the whole service: if serving-time cleaning
      ever drifted from training-time cleaning, the model would see a
      different feature distribution live than it was evaluated on.
    - Return the predicted category plus the full probability distribution,
      so the caller (the Streamlit dashboard) can show a confidence chart,
      not just a single label.
    - Expose Prometheus metrics at /metrics for Grafana dashboards.
"""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import mlflow
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from backend.app.model_registry import registry
from backend.app.schemas import (
    CategoryProbability,
    HealthResponse,
    TicketClassificationRequest,
    TicketClassificationResponse,
)
from config.settings import settings
from orchestration.pipeline.clean import clean_ticket_text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("support_ticket_api")

app = FastAPI(
    title="Support Ticket NLP Triage API",
    description="Classifies raw, uncleaned support tickets into triage categories using an MLflow-registered model.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

REQUEST_COUNT = Counter(
    "classification_requests_total", "Total ticket classification requests", ["predicted_category", "status"]
)
REQUEST_LATENCY = Histogram(
    "classification_request_latency_seconds", "Ticket classification request latency"
)


@app.on_event("startup")
def on_startup() -> None:
    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    try:
        registry.load()
    except Exception as exc:  # noqa: BLE001 -- surfaced via /health, not fatal at startup
        logger.warning("Could not load champion model at startup: %s", exc)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok" if registry.is_loaded() else "degraded",
        model_loaded=registry.is_loaded(),
        mlflow_tracking_uri=settings.mlflow_tracking_uri,
    )


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/admin/reload")
def reload_model() -> dict:
    try:
        registry.load()
    except Exception as exc:  # noqa: BLE001
        return {"loaded": False, "error": str(exc)}
    version, model_family = registry.version_info()
    return {"loaded": True, "version": version, "model_family": model_family}


@app.post("/classify", response_model=TicketClassificationResponse)
def classify(request: TicketClassificationRequest) -> TicketClassificationResponse:
    start_time = time.perf_counter()

    try:
        model = registry.get()
    except RuntimeError as exc:
        REQUEST_COUNT.labels(predicted_category="none", status="error").inc()
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    cleaning_result = clean_ticket_text(request.raw_text)
    cleaned_text = cleaning_result["cleaned_text"]

    if not cleaned_text.strip():
        REQUEST_COUNT.labels(predicted_category="none", status="error").inc()
        raise HTTPException(
            status_code=422,
            detail="Ticket text contained no classifiable content after cleaning "
                   "(e.g. it was only HTML/boilerplate).",
        )

    try:
        probabilities = model.predict_proba([cleaned_text])[0]
        classes = model.classes_
    except Exception as exc:  # noqa: BLE001 -- surfaced to caller as a 500 with context
        REQUEST_COUNT.labels(predicted_category="none", status="error").inc()
        raise HTTPException(status_code=500, detail=f"Classification failed: {exc}") from exc

    ranked = sorted(zip(classes, probabilities), key=lambda pair: pair[1], reverse=True)
    predicted_category, confidence = ranked[0]

    version, model_family = registry.version_info()

    REQUEST_COUNT.labels(predicted_category=predicted_category, status="success").inc()
    REQUEST_LATENCY.observe(time.perf_counter() - start_time)

    return TicketClassificationResponse(
        predicted_category=predicted_category,
        confidence=round(float(confidence), 4),
        probabilities=[
            CategoryProbability(category=cat, probability=round(float(prob), 4))
            for cat, prob in ranked
        ],
        cleaned_text=cleaned_text,
        model_family=model_family,
        model_version=version,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.app.main:app", host=settings.backend_host, port=settings.backend_port, reload=True)
