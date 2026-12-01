"""Model Registry and Inference endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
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
from backend.app.services.inference_service import predict_with_model
from backend.app.services.registry_service import (
    promote_model,
    rollback_model,
    serialize_model,
)

router = APIRouter(prefix="/models", tags=["models"])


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
