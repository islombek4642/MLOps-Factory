"""Dataset management and profiling endpoints."""

from __future__ import annotations

import io

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import require_roles
from backend.app.models.entities import DatasetRecord, User
from backend.app.schemas.api_schemas import DatasetCreateRequest, DatasetResponse
from backend.app.services.dataset_service import (
    create_synthetic_dataset,
    create_uploaded_dataset,
    get_dataset_profile,
)

router = APIRouter(prefix="/datasets", tags=["datasets"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@router.post("", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
def create_dataset(
    payload: DatasetCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
):
    """Generate and register a versioned Telco Churn dataset."""
    return create_synthetic_dataset(
        db=db,
        settings=request.app.state.settings,
        user_id=current_user.id,
        dataset_id=payload.dataset_id,
        version=payload.version,
        n_samples=payload.n_samples,
        random_state=payload.random_state,
    )


@router.post("/upload", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset_csv(
    request: Request,
    file: UploadFile = File(...),
    dataset_id: str = Form("telco_churn"),
    version: str = Form("1.0.0"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
):
    """Upload, validate, and version a CSV dataset."""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .csv files are accepted.",
        )
    raw = await file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Uploaded file exceeds 10MB limit.",
        )
    df = pd.read_csv(io.BytesIO(raw))
    return create_uploaded_dataset(
        db=db,
        settings=request.app.state.settings,
        user_id=current_user.id,
        df=df,
        dataset_id=dataset_id,
        version=version,
    )


@router.get("", response_model=list[DatasetResponse])
def list_datasets(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "ml_engineer", "viewer")),
):
    """List all registered datasets."""
    return db.query(DatasetRecord).order_by(DatasetRecord.id.desc()).all()


@router.get("/{record_id}/profile")
def dataset_profile(
    record_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "ml_engineer", "viewer")),
):
    """Return schema and data quality report for a dataset."""
    return get_dataset_profile(db, record_id)
