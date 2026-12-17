"""Dataset inspection utility for the ULB Credit Card Fraud Detection dataset."""

import json
from pathlib import Path
import pandas as pd

RAW_DATA_PATH = Path("data/raw/creditcard.csv")
REPORT_PATH = Path("data/dataset_summary.json")


def inspect_dataset(path: Path = RAW_DATA_PATH) -> dict:
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {path.resolve()}. "
            "Please download creditcard.csv from "
            "https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud "
            "and place it in data/raw/creditcard.csv."
        )

    df = pd.read_csv(path)
    missing_counts = df.isnull().sum()
    total_missing = int(missing_counts.sum())
    duplicate_rows = int(df.duplicated().sum())

    class_counts = df["Class"].value_counts().to_dict()
    legit_count = int(class_counts.get(0, 0))
    fraud_count = int(class_counts.get(1, 0))
    total_rows = int(len(df))
    fraud_pct = round((fraud_count / total_rows) * 100, 4) if total_rows else 0.0

    summary = {
        "file_path": str(path),
        "file_size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        "rows": total_rows,
        "columns": int(df.shape[1]),
        "column_names": list(df.columns),
        "total_missing_values": total_missing,
        "duplicate_rows": duplicate_rows,
        "class_distribution": {
            "legitimate_0": legit_count,
            "fraudulent_1": fraud_count,
            "fraud_percentage": fraud_pct,
        },
        "amount_stats": {
            "min": float(df["Amount"].min()),
            "median": float(df["Amount"].median()),
            "mean": round(float(df["Amount"].mean()), 4),
            "max": float(df["Amount"].max()),
        },
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    info = inspect_dataset()
    print(json.dumps(info, indent=2))
