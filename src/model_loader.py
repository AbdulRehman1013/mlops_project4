"""Model loading utilities supporting MLflow Model Registry and local joblib fallback."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Tuple
import joblib

DEFAULT_MODEL_PATH = Path(os.getenv("MODEL_PATH", "models/fraud_rf_pipeline.joblib"))
DEFAULT_METADATA_PATH = Path(os.getenv("MODEL_METADATA_PATH", "models/model_metadata.json"))


def load_model_and_metadata() -> Tuple[Any, Dict[str, Any]]:
    """Load the trained fraud detection pipeline and its metadata.

    If USE_MLFLOW_REGISTRY=true is set, loads from the MLflow Model Registry URI;
    otherwise loads the serialized scikit-learn pipeline from disk.
    """
    metadata: Dict[str, Any] = {}
    if DEFAULT_METADATA_PATH.exists():
        metadata = json.loads(DEFAULT_METADATA_PATH.read_text(encoding="utf-8"))

    use_registry = os.getenv("USE_MLFLOW_REGISTRY", "false").lower() == "true"
    if use_registry:
        import mlflow.sklearn

        tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
        model_name = os.getenv("MLFLOW_MODEL_NAME", "fraud-detection-rf")
        model_version = os.getenv("MLFLOW_MODEL_VERSION", metadata.get("mlflow_model_version", "1"))
        mlflow.set_tracking_uri(tracking_uri)
        model_uri = f"models:/{model_name}/{model_version}"
        model = mlflow.sklearn.load_model(model_uri)
        metadata["loaded_from"] = model_uri
        return model, metadata

    if not DEFAULT_MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Trained model not found at {DEFAULT_MODEL_PATH}. Run `python -m src.train` first."
        )

    model = joblib.load(DEFAULT_MODEL_PATH)
    metadata["loaded_from"] = str(DEFAULT_MODEL_PATH)
    return model, metadata
