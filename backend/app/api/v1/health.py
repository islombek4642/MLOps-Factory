"""Service health check and Prometheus-format metrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.entities import DatasetRecord, ModelVersion, TrainingJob

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Verify database connectivity and active production model status."""
    db.execute(text("SELECT 1"))
    prod = db.query(ModelVersion).filter(ModelVersion.stage == "production").first()
    return {
        "status": "ok",
        "database": "connected",
        "production_model_id": prod.id if prod else None,
        "production_model_version": prod.version_number if prod else None,
    }


@router.get("/metrics", response_class=PlainTextResponse)
def prometheus_metrics(db: Session = Depends(get_db)):
    """Expose platform counters in Prometheus text exposition format."""
    datasets_count = db.query(DatasetRecord).count()
    jobs_count = db.query(TrainingJob).count()
    models_count = db.query(ModelVersion).count()
    prod = db.query(ModelVersion).filter(ModelVersion.stage == "production").first()
    prod_ver = prod.version_number if prod else 0
    return (
        "# HELP mlops_datasets_total Total registered datasets\n"
        "# TYPE mlops_datasets_total gauge\n"
        f"mlops_datasets_total {datasets_count}\n"
        "# HELP mlops_training_jobs_total Total training jobs\n"
        "# TYPE mlops_training_jobs_total gauge\n"
        f"mlops_training_jobs_total {jobs_count}\n"
        "# HELP mlops_models_total Total registered model versions\n"
        "# TYPE mlops_models_total gauge\n"
        f"mlops_models_total {models_count}\n"
        "# HELP mlops_production_model_version Active production model version\n"
        "# TYPE mlops_production_model_version gauge\n"
        f"mlops_production_model_version {prod_ver}\n"
    )
