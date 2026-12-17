"""Model evaluation utilities for imbalanced fraud detection."""

import json
from pathlib import Path
from typing import Dict, Any
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def evaluate_model(
    model: Any,
    X_test,
    y_test,
    metrics_path: Path = Path("models/evaluation_metrics.json"),
    cm_plot_path: Path = Path("models/confusion_matrix.png"),
) -> Dict[str, Any]:
    """Evaluate a fitted classifier on held-out test data and save metrics + plot."""
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 6),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 6),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 6),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 6),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 6),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
        "test_samples": int(len(y_test)),
        "test_fraud_cases": int(np.sum(y_test == 1)),
        "test_legitimate_cases": int(np.sum(y_test == 0)),
    }

    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Save confusion matrix figure for presentation and MLflow artifact logging
    fig, ax = plt.subplots(figsize=(5, 4))
    cm = np.array([[tn, fp], [fn, tp]])
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax)
    classes = ["Legitimate (0)", "Fraud (1)"]
    ax.set(
        xticks=[0, 1],
        yticks=[0, 1],
        xticklabels=classes,
        yticklabels=classes,
        title="Random Forest Confusion Matrix (Test Set)",
        ylabel="Actual Label",
        xlabel="Predicted Label",
    )
    thresh = cm.max() / 2.0
    for i in range(2):
        for j in range(2):
            ax.text(
                j,
                i,
                format(cm[i, j], "d"),
                ha="center",
                va="center",
                color="white" if cm[i, j] > thresh else "black",
            )
    fig.tight_layout()
    fig.savefig(cm_plot_path, dpi=150)
    plt.close(fig)

    return metrics
