"""Drift monitoring endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import require_roles
from backend.app.models.entities import User
from backend.app.schemas.api_schemas import DriftCheckRequest
from backend.app.services.drift_service import check_dataset_drift

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.post("/drift")
def run_drift_check(
    payload: DriftCheckRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "ml_engineer")),
):
    """Evaluate data drift for incoming records against a reference dataset."""
    return check_dataset_drift(db, payload.dataset_record_id, payload.records)
