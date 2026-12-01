"""Service health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.entities import ModelVersion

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
