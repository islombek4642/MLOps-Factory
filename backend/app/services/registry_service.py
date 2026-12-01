"""Model registry promotion and rollback service."""

from __future__ import annotations

import json

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models.entities import ModelVersion, User
from backend.app.services.audit_service import record_audit


def serialize_model(model: ModelVersion) -> dict:
    """Serialize ModelVersion ORM entity for API responses."""
    return {
        "id": model.id,
        "name": model.name,
        "version_number": model.version_number,
        "stage": model.stage,
        "mlflow_run_id": model.mlflow_run_id,
        "dataset_version": model.dataset_version,
        "git_commit": model.git_commit,
        "metrics": json.loads(model.metrics_json or "{}"),
        "passed_gate": model.passed_gate,
        "created_at": model.created_at,
    }


def promote_model(
    db: Session,
    model_id: int,
    target_stage: str,
    actor: User,
) -> ModelVersion:
    """Promote a model version to staging or production."""
    if target_stage == "production" and actor.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can promote a model to production.",
        )

    model = db.query(ModelVersion).filter(ModelVersion.id == model_id).first()
    if model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found.")

    if not model.passed_gate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Model failed regression gate and cannot be promoted.",
        )

    if target_stage == "production":
        db.query(ModelVersion).filter(
            ModelVersion.name == model.name,
            ModelVersion.stage == "production",
            ModelVersion.id != model.id,
        ).update({"stage": "archived"})
        model.approved_by = actor.id

    model.stage = target_stage
    db.commit()
    db.refresh(model)
    record_audit(
        db,
        actor.id,
        "model.promote",
        "model_version",
        model.id,
        {"target_stage": target_stage, "version_number": model.version_number},
    )
    return model


def rollback_model(db: Session, model_id: int, actor: User) -> ModelVersion:
    """Roll back production to a specified previously-gated model version."""
    model = db.query(ModelVersion).filter(ModelVersion.id == model_id).first()
    if model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found.")
    if not model.passed_gate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot roll back to a model that failed regression gate.",
        )

    db.query(ModelVersion).filter(
        ModelVersion.name == model.name,
        ModelVersion.stage == "production",
        ModelVersion.id != model.id,
    ).update({"stage": "archived"})

    model.stage = "production"
    model.approved_by = actor.id
    db.commit()
    db.refresh(model)
    record_audit(
        db,
        actor.id,
        "model.rollback",
        "model_version",
        model.id,
        {"version_number": model.version_number},
    )
    return model
