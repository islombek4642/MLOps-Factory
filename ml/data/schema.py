"""Telco Customer Churn dataset schema and validation rules."""

from __future__ import annotations

import pandas as pd

ID_COL: str = "customerID"
TARGET_COL: str = "Churn"

NUMERIC_COLS: list[str] = ["tenure", "MonthlyCharges", "TotalCharges"]

CATEGORICAL_COLS: list[str] = [
    "gender",
    "SeniorCitizen",
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
]

REQUIRED_COLS: list[str] = [ID_COL, *NUMERIC_COLS, *CATEGORICAL_COLS, TARGET_COL]

NUMERIC_BOUNDS: dict[str, tuple[float, float]] = {
    "tenure": (0.0, 120.0),
    "MonthlyCharges": (0.0, 500.0),
    "TotalCharges": (0.0, 50000.0),
}


class DatasetValidationError(ValueError):
    """Raised when an input dataset violates schema or range constraints."""


def validate_and_normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Validate required columns, ranges, and normalize Churn target to {0, 1}."""
    if df.empty:
        raise DatasetValidationError("Dataset must not be empty.")

    missing = [col for col in REQUIRED_COLS if col not in df.columns]
    if missing:
        raise DatasetValidationError(f"Missing required columns: {missing}")

    clean = df.copy()

    for col in NUMERIC_COLS:
        clean[col] = pd.to_numeric(clean[col], errors="coerce")
        low, high = NUMERIC_BOUNDS[col]
        non_null = clean[col].dropna()
        if ((non_null < low) | (non_null > high)).any():
            raise DatasetValidationError(
                f"Column '{col}' contains values outside [{low}, {high}]."
            )

    target = clean[TARGET_COL]
    if target.dtype == object or pd.api.types.is_string_dtype(target):
        mapping = {"Yes": 1, "No": 0, "1": 1, "0": 0}
        mapped = target.astype(str).str.strip().map(mapping)
        if mapped.isna().any():
            raise DatasetValidationError(
                f"Column '{TARGET_COL}' contains invalid values; expected Yes/No or 0/1."
            )
        clean[TARGET_COL] = mapped.astype(int)
    else:
        numeric_target = pd.to_numeric(target, errors="coerce")
        if numeric_target.isna().any() or not set(numeric_target.unique()).issubset({0, 1}):
            raise DatasetValidationError(
                f"Column '{TARGET_COL}' must contain only 0 and 1."
            )
        clean[TARGET_COL] = numeric_target.astype(int)

    return clean
