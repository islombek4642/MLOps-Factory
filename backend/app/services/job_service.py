"""Training job orchestration and candidate model registration."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.models.entities import DatasetRecord, ModelVersion, TrainingJob
from backend.app.services.audit_service import record_audit
from ml.training.config import TrainingConfig
from ml.training.trainer import get_git_commit, train_and_track


def run_training_job(
    db: Session,
    settings: Settings,
    user_id: int,
    dataset_record_id: int,
    model_type: str,
    random_state: int,
    model_name: str,
) -> TrainingJob:
    """Create and execute a training job, registering a candidate ModelVersion."""
    dataset = db.query(DatasetRecord).filter(DatasetRecord.id == dataset_record_id).first()
    if dataset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    job = TrainingJob(
        dataset_record_id=dataset.id,
        model_type=model_type,
        random_state=random_state,
        status="running",
        created_by=user_id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    try:
        df = pd.read_csv(dataset.csv_path)
        cfg = TrainingConfig(
            model_type=model_type,  # type: ignore[arg-type]
            random_state=random_state,
            dataset_id=dataset.dataset_id,
            dataset_version=dataset.version,
            tracking_uri=settings.mlflow_tracking_uri,
        )
        out = train_and_track(df, cfg, dataset_sha256=dataset.sha256)
        metrics_payload = {
            "val_metrics": out.val_metrics,
            "test_metrics": out.test_metrics,
            "gate_reasons": out.gate_reasons,
        }
        job.status = "succeeded"
        job.mlflow_run_id = out.run_id
        job.metrics_json = json.dumps(metrics_payload)
        job.passed_gate = out.passed_gate
        job.finished_at = datetime.now(timezone.utc)

        max_ver = (
            db.query(func.max(ModelVersion.version_number))
            .filter(ModelVersion.name == model_name)
            .scalar()
            or 0
        )
        model_version = ModelVersion(
            name=model_name,
            version_number=int(max_ver) + 1,
            stage="candidate",
            mlflow_run_id=out.run_id,
            dataset_version=dataset.version,
            git_commit=get_git_commit(),
            metrics_json=json.dumps(metrics_payload),
            passed_gate=out.passed_gate,
            created_by=user_id,
        )
        db.add(model_version)
        db.commit()
        db.refresh(job)
        record_audit(
            db,
            user_id,
            "job.succeeded",
            "training_job",
            job.id,
            {"mlflow_run_id": out.run_id, "passed_gate": out.passed_gate},
        )
    except Exception as exc:
        job.status = "failed"
        job.error_message = str(exc)
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(job)
        record_audit(db, user_id, "job.failed", "training_job", job.id, {"error": str(exc)})

    return job
