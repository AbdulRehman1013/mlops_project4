"""Train Random Forest fraud detection pipeline and log to MLflow."""

import json
import os
from pathlib import Path
import joblib
import mlflow
import mlflow.sklearn
from mlflow.models import infer_signature
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

from src.data_preprocessing import (
    RAW_DATA_PATH,
    build_preprocessor,
    load_dataset,
    split_data,
)
from src.evaluate import evaluate_model

MODEL_PATH = Path("models/fraud_rf_pipeline.joblib")
METADATA_PATH = Path("models/model_metadata.json")
DEFAULT_PARAMS = {
    "n_estimators": 100,
    "max_depth": 12,
    "n_jobs": 2,
    "class_weight": "balanced",
    "random_state": 42,
}


def train_and_log(
    data_path: Path = RAW_DATA_PATH,
    use_mlflow: bool = True,
    experiment_name: str = "fraud-detection-random-forest",
    registered_model_name: str = "fraud-detection-rf",
) -> dict:
    """Load data, train Random Forest pipeline, evaluate, and optionally log to MLflow."""
    df = load_dataset(data_path, drop_duplicates=True)
    X_train, X_test, y_train, y_test = split_data(df, test_size=0.2, random_state=42)

    pipeline = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            ("classifier", RandomForestClassifier(**DEFAULT_PARAMS)),
        ]
    )

    pipeline.fit(X_train, y_train)
    metrics = evaluate_model(pipeline, X_test, y_test)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)

    metadata = {
        "model_type": "RandomForestClassifier",
        "model_path": str(MODEL_PATH),
        "params": DEFAULT_PARAMS,
        "dataset_rows_after_dedup": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "mlflow_registered_model": registered_model_name if use_mlflow else None,
        "mlflow_model_version": None,
        "mlflow_run_id": None,
        "metrics": metrics,
    }

    if use_mlflow:
        tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
        mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment(experiment_name)

        with mlflow.start_run(run_name="random-forest-baseline") as run:
            mlflow.log_params(DEFAULT_PARAMS)
            mlflow.log_param("test_size", 0.2)
            mlflow.log_param("drop_duplicates", True)
            mlflow.log_param("train_rows", len(X_train))
            mlflow.log_param("test_rows", len(X_test))

            mlflow.log_metric("accuracy", metrics["accuracy"])
            mlflow.log_metric("precision", metrics["precision"])
            mlflow.log_metric("recall", metrics["recall"])
            mlflow.log_metric("f1_score", metrics["f1_score"])
            mlflow.log_metric("roc_auc", metrics["roc_auc"])
            mlflow.log_metric("true_positives", metrics["confusion_matrix"]["tp"])
            mlflow.log_metric("false_positives", metrics["confusion_matrix"]["fp"])
            mlflow.log_metric("false_negatives", metrics["confusion_matrix"]["fn"])
            mlflow.log_metric("true_negatives", metrics["confusion_matrix"]["tn"])

            mlflow.log_artifact("models/evaluation_metrics.json")
            mlflow.log_artifact("models/confusion_matrix.png")

            signature = infer_signature(X_train.head(5), pipeline.predict(X_train.head(5)))
            model_info = mlflow.sklearn.log_model(
                sk_model=pipeline,
                artifact_path="model",
                signature=signature,
                registered_model_name=registered_model_name,
            )
            metadata["mlflow_run_id"] = run.info.run_id
            metadata["mlflow_model_version"] = (
                str(model_info.registered_model_version)
                if getattr(model_info, "registered_model_version", None) is not None
                else "1"
            )

    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    use_mlflow_flag = os.getenv("DISABLE_MLFLOW", "false").lower() != "true"
    result = train_and_log(use_mlflow=use_mlflow_flag)
    print(json.dumps(result, indent=2))
