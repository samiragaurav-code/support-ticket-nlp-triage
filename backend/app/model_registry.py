"""
Loads the current "champion"-aliased ticket triage model from the local
MLflow Model Registry, with a small in-process cache so every request
doesn't re-download model artifacts. A background poll (or the /admin/reload
endpoint) can refresh this cache when `training/src/train.py` promotes a new
champion, without requiring an API restart.
"""

from __future__ import annotations

import logging
import threading
from typing import Any

import mlflow
import mlflow.sklearn

from config.settings import settings

logger = logging.getLogger("support_ticket_api.model_registry")


class ModelRegistry:
    """
    Loads the champion model via the `mlflow.sklearn` flavor rather than the
    generic `mlflow.pyfunc` flavor. The pyfunc flavor's `.predict()` only
    returns hard labels; the Streamlit UI needs a full probability
    distribution over categories for its confidence chart, which requires
    the underlying sklearn Pipeline's `.predict_proba()` -- only available
    through the native sklearn flavor.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._model: Any | None = None
        self._version: str = "unknown"
        self._model_family: str = "unknown"

    def load(self) -> None:
        client = mlflow.MlflowClient()
        name = settings.mlflow_registered_model_name
        model_version = client.get_model_version_by_alias(name, "champion")
        model_uri = f"models:/{name}@champion"

        model = mlflow.sklearn.load_model(model_uri)

        with self._lock:
            self._model = model
            self._version = str(model_version.version)
            self._model_family = model_version.tags.get("model_family", "unknown")

        logger.info("Loaded champion model: %s v%s (%s)", name, model_version.version, self._model_family)

    def get(self) -> Any:
        with self._lock:
            model = self._model
        if model is None:
            raise RuntimeError(
                "No champion model loaded yet. Has training/src/train.py been run?"
            )
        return model

    def is_loaded(self) -> bool:
        with self._lock:
            return self._model is not None

    def version_info(self) -> tuple[str, str]:
        with self._lock:
            return self._version, self._model_family


registry = ModelRegistry()
