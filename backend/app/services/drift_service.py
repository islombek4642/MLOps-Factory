"""Drift monitoring service."""

from __future__ import annotations

from dataclasses import asdict

import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models.entities import DatasetRecord
from backend.app.schemas.api_schemas import PredictRecord
from ml.monitoring.drift import evaluate_drift


def check_dataset_drift(
    db: Session,
    dataset_record_id: int,
    records: list[PredictRecord],
) -> dict:
    """Compare incoming records against a reference versioned dataset."""
    dataset = db.query(DatasetRecord).filter(DatasetRecord.id == dataset_record_id).first()
    if dataset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    reference_df = pd.read_csv(dataset.csv_path)
    current_df = pd.DataFrame([r.model_dump() for r in records])
    report = evaluate_drift(reference_df=reference_df, current_df=current_df)
    return asdict(report)
