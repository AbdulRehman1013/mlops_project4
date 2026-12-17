"""Data loading, cleaning, splitting, and preprocessing for fraud detection."""

from pathlib import Path
from typing import Tuple
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

RAW_DATA_PATH = Path("data/raw/creditcard.csv")
FEATURE_COLUMNS = ["Time"] + [f"V{i}" for i in range(1, 29)] + ["Amount"]
TARGET_COLUMN = "Class"


def load_dataset(path: Path = RAW_DATA_PATH, drop_duplicates: bool = True) -> pd.DataFrame:
    """Load the credit card fraud CSV and optionally drop exact duplicate rows."""
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")
    df = pd.read_csv(path)
    if drop_duplicates:
        df = df.drop_duplicates().reset_index(drop=True)
    return df


def split_data(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Perform a stratified train/test split to preserve fraud class ratio."""
    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]
    return train_test_split(
        X,
        y,
        test_size=test_size,
        stratify=y,
        random_state=random_state,
    )


def build_preprocessor() -> ColumnTransformer:
    """Scale Time and Amount while passing PCA features V1-V28 through unchanged."""
    return ColumnTransformer(
        transformers=[
            ("scale_time_amount", StandardScaler(), ["Time", "Amount"]),
        ],
        remainder="passthrough",
        verbose_feature_names_out=False,
    )
