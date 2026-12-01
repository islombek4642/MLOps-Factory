"""Model Registry and Inference endpoints."""

from __future__ import annotations

import random

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import require_roles
from backend.app.models.entities import ModelVersion, User
from backend.app.schemas.api_schemas import (
    ModelVersionResponse,
    PredictRecord,
    PredictResponse,
    PromoteRequest,
)
from backend.app.services.audit_service import record_audit
from backend.app.services.inference_service import predict_with_model
from backend.app.services.registry_service import (
    promote_model,
    rollback_model,
    serialize_model,
)

router = APIRouter(prefix="/models", tags=["models"])


class CanaryConfigRequest(BaseModel):
    traffic_percent: int = Field(ge=0, le=100)


@router.get("", response_model=list[ModelVersionResponse])
def list_models(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "ml_engineer", "viewer")),
):
    """List registered model versions."""
    models = db.query(ModelVersion).order_by(ModelVersion.id.asc()).all()
    return [serialize_model(m) for m in models]


@router.post("/{model_id}/promote", response_model=ModelVersionResponse)
def promote(
    model_id: int,
    payload: PromoteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "ml_engineer")),
):
    """Promote a model version to staging or production."""
    model = promote_model(db, model_id, payload.target_stage, current_user)
    return serialize_model(model)


@router.post("/{model_id}/rollback", response_model=ModelVersionResponse)
def rollback(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    """Roll back production to the specified model version."""
    model = rollback_model(db, model_id, current_user)
    return serialize_model(model)


@router.post("/route/predict", response_model=PredictResponse)
def predict_routed(
    payload: PredictRecord,
    request: Request,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "ml_engineer", "viewer")),
):
    """Route inference between production and optional canary model."""
    canary = getattr(request.app.state, "canary_config", None)
    if canary and canary.get("traffic_percent", 0) > 0:
        if random.randint(1, 100) <= canary["traffic_percent"]:
            return predict_with_model(
                db, request.app.state.settings, canary["model_id"], payload
            )

    prod = db.query(ModelVersion).filter(ModelVersion.stage == "production").first()
    if prod is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active production model available.",
        )
    return predict_with_model(db, request.app.state.settings, prod.id, payload)


@router.post("/{model_id}/predict", response_model=PredictResponse)
def predict(
    model_id: int,
    payload: PredictRecord,
    request: Request,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "ml_engineer", "viewer")),
):
    """Run churn inference using the specified model version."""
    return predict_with_model(db, request.app.state.settings, model_id, payload)


@router.post("/{model_id}/canary")
def configure_canary(
    model_id: int,
    payload: CanaryConfigRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    """Configure canary traffic percentage (0..100) for a gated model."""
    model = db.query(ModelVersion).filter(ModelVersion.id == model_id).first()
    if model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found.")
    if not model.passed_gate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot route canary traffic to a model that failed regression gate.",
        )
    request.app.state.canary_config = {
        "model_id": model.id,
        "traffic_percent": payload.traffic_percent,
    }
    record_audit(
        db,
        current_user.id,
        "model.canary",
        "model_version",
        model.id,
        {"traffic_percent": payload.traffic_percent},
    )
    return request.app.state.canary_config
