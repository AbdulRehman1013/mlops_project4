"""FastAPI application for real-time credit card fraud prediction with Prometheus metrics."""

from contextlib import asynccontextmanager
import time
from typing import Any, Dict
import pandas as pd
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

from api.schemas import PredictionResponse, TransactionInput
from src.data_preprocessing import FEATURE_COLUMNS
from src.model_loader import load_model_and_metadata

# Prometheus metrics
API_REQUESTS_TOTAL = Counter(
    "fraud_api_requests_total",
    "Total HTTP requests received by the Fraud Detection API",
    ["method", "endpoint", "status_code"],
)
API_REQUEST_DURATION = Histogram(
    "fraud_api_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
)
API_ERRORS_TOTAL = Counter(
    "fraud_api_errors_total",
    "Total failed or invalid API requests",
    ["endpoint", "error_type"],
)
PREDICTIONS_TOTAL = Counter(
    "fraud_predictions_total",
    "Total fraud predictions served by outcome",
    ["outcome"],
)
FRAUD_PROBABILITY_HIST = Histogram(
    "fraud_prediction_probability",
    "Distribution of predicted fraud probabilities",
    buckets=(0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 1.0),
)
API_UP = Gauge("fraud_api_up", "1 when the API and model are loaded and ready")
MODEL_PRECISION = Gauge("fraud_model_precision", "Offline test precision of the active model")
MODEL_RECALL = Gauge("fraud_model_recall", "Offline test recall of the active model")
MODEL_F1 = Gauge("fraud_model_f1_score", "Offline test F1-score of the active model")
MODEL_ROC_AUC = Gauge("fraud_model_roc_auc", "Offline test ROC-AUC of the active model")
MODEL_ACCURACY = Gauge("fraud_model_accuracy", "Offline test accuracy of the active model")
MODEL_VERSION_INFO = Gauge(
    "fraud_model_version_info",
    "Active model version metadata",
    ["model_name", "version"],
)

app_state: Dict[str, Any] = {"model": None, "metadata": {}, "start_time": time.time()}


def _populate_model_metrics(metadata: Dict[str, Any]) -> None:
    metrics = metadata.get("metrics", {})
    if metrics:
        MODEL_PRECISION.set(float(metrics.get("precision", 0.0)))
        MODEL_RECALL.set(float(metrics.get("recall", 0.0)))
        MODEL_F1.set(float(metrics.get("f1_score", 0.0)))
        MODEL_ROC_AUC.set(float(metrics.get("roc_auc", 0.0)))
        MODEL_ACCURACY.set(float(metrics.get("accuracy", 0.0)))

    model_name = str(metadata.get("mlflow_registered_model") or "fraud-detection-rf")
    version = str(metadata.get("mlflow_model_version") or "1")
    MODEL_VERSION_INFO.labels(model_name=model_name, version=version).set(1)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    model, metadata = load_model_and_metadata()
    app_state["model"] = model
    app_state["metadata"] = metadata
    app_state["start_time"] = time.time()
    _populate_model_metrics(metadata)
    API_UP.set(1)
    yield
    API_UP.set(0)


app = FastAPI(
    title="Real-Time Fraud Detection API",
    description=(
        "Predicts whether a financial transaction is Fraudulent or Legitimate "
        "using a Scikit-learn Random Forest pipeline tracked with MLflow."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def prometheus_middleware(request: Request, call_next):
    start = time.perf_counter()
    endpoint = request.url.path
    try:
        response = await call_next(request)
        status_code = str(response.status_code)
    except Exception:
        API_ERRORS_TOTAL.labels(endpoint=endpoint, error_type="unhandled_exception").inc()
        API_REQUESTS_TOTAL.labels(
            method=request.method, endpoint=endpoint, status_code="500"
        ).inc()
        raise
    duration = time.perf_counter() - start
    API_REQUEST_DURATION.labels(method=request.method, endpoint=endpoint).observe(duration)
    API_REQUESTS_TOTAL.labels(
        method=request.method, endpoint=endpoint, status_code=status_code
    ).inc()
    if int(status_code) >= 400:
        API_ERRORS_TOTAL.labels(endpoint=endpoint, error_type=f"http_{status_code}").inc()
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "error": "Invalid transaction payload",
            "details": exc.errors(),
        },
    )


@app.get("/", tags=["Status"])
def root() -> Dict[str, Any]:
    """Application status endpoint."""
    return {
        "service": "Real-Time Fraud Detection API",
        "status": "running",
        "model_loaded": app_state["model"] is not None,
        "model_version": str(app_state["metadata"].get("mlflow_model_version") or "1"),
        "docs_url": "/docs",
    }


@app.get("/health", tags=["Health"])
def health() -> Dict[str, Any]:
    """Readiness and liveness health check."""
    if app_state["model"] is None:
        raise HTTPException(status_code=503, detail="Model is not loaded")
    return {
        "status": "healthy",
        "uptime_seconds": round(time.time() - app_state["start_time"], 2),
        "model_source": app_state["metadata"].get("loaded_from", "unknown"),
    }


@app.post("/predict", response_model=PredictionResponse, tags=["Prediction"])
def predict(transaction: TransactionInput) -> PredictionResponse:
    """Predict whether a financial transaction is Fraudulent or Legitimate."""
    model = app_state.get("model")
    if model is None:
        raise HTTPException(status_code=503, detail="Prediction model is unavailable")

    payload = transaction.model_dump()
    df = pd.DataFrame([payload], columns=FEATURE_COLUMNS)

    pred = int(model.predict(df)[0])
    probs = model.predict_proba(df)[0]
    legit_prob = round(float(probs[0]), 6)
    fraud_prob = round(float(probs[1]), 6)
    label = "Fraudulent" if pred == 1 else "Legitimate"

    PREDICTIONS_TOTAL.labels(outcome=label).inc()
    FRAUD_PROBABILITY_HIST.observe(fraud_prob)

    return PredictionResponse(
        prediction=pred,
        prediction_label=label,
        fraud_probability=fraud_prob,
        legitimate_probability=legit_prob,
        model_version=str(app_state["metadata"].get("mlflow_model_version") or "1"),
    )


@app.get("/metrics", tags=["Monitoring"])
def metrics() -> Response:
    """Expose Prometheus metrics."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
