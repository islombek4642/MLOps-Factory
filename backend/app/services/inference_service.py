"""MLflow-backed model inference service."""

from __future__ import annotations

import mlflow
import mlflow.sklearn
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.models.entities import ModelVersion
from backend.app.schemas.api_schemas import PredictRecord


def predict_with_model(
    db: Session,
    settings: Settings,
    model_id: int,
    record: PredictRecord,
) -> dict:
    """Load model from MLflow tracking store and run single-record inference."""
    model = db.query(ModelVersion).filter(ModelVersion.id == model_id).first()
    if model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found.")

    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    pipeline = mlflow.sklearn.load_model(f"runs:/{model.mlflow_run_id}/model")

    df = pd.DataFrame([record.model_dump()])
    prob = float(pipeline.predict_proba(df)[0, 1])
    pred = int(prob >= 0.5)
    return {
        "model_id": model.id,
        "model_version": model.version_number,
        "stage": model.stage,
        "predicted_churn": pred,
        "churn_probability": round(prob, 6),
    }
