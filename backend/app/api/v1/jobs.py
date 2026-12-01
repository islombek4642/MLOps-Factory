"""Training job endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import require_roles
from backend.app.models.entities import TrainingJob, User
from backend.app.schemas.api_schemas import JobCreateRequest, JobResponse
from backend.app.services.job_service import run_training_job

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
):
    """Launch a reproducible training job and register candidate model."""
    return run_training_job(
        db=db,
        settings=request.app.state.settings,
        user_id=current_user.id,
        dataset_record_id=payload.dataset_record_id,
        model_type=payload.model_type,
        random_state=payload.random_state,
        model_name=payload.model_name,
    )


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "ml_engineer", "viewer")),
):
    """Get training job status."""
    job = db.query(TrainingJob).filter(TrainingJob.id == job_id).first()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return job


@router.get("/{job_id}/results")
def get_job_results(
    job_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "ml_engineer", "viewer")),
):
    """Get training job evaluation metrics and gate results."""
    job = db.query(TrainingJob).filter(TrainingJob.id == job_id).first()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    metrics = json.loads(job.metrics_json or "{}")
    return {
        "job_id": job.id,
        "status": job.status,
        "mlflow_run_id": job.mlflow_run_id,
        "passed_gate": job.passed_gate,
        **metrics,
    }
