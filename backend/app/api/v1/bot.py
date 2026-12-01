"""Telegram bot linking, commands, alerts, and reporting endpoints."""

from __future__ import annotations

import io
import secrets
from datetime import datetime, timezone

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.entities import (
    AlertEvent,
    DatasetRecord,
    ModelVersion,
    TelegramLink,
    TrainingJob,
    User,
)
from backend.app.services.audit_service import record_audit
from backend.app.services.dataset_service import create_uploaded_dataset
from backend.app.services.job_service import run_training_job

router = APIRouter(prefix="/bot", tags=["bot"])


class VerifyLinkRequest(BaseModel):
    code: str
    telegram_chat_id: str
    telegram_username: str | None = None


class BotRunRequest(BaseModel):
    dataset_record_id: int
    model_type: str = "gbdt"
    random_state: int = 42
    model_name: str = "telco-churn"


def _resolve_linked_user(db: Session, chat_id: str) -> User:
    link = (
        db.query(TelegramLink)
        .filter(TelegramLink.telegram_chat_id == chat_id, TelegramLink.is_used.is_(True))
        .order_by(TelegramLink.id.desc())
        .first()
    )
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Telegram account not linked. Use /link <code> first.",
        )
    user = db.query(User).filter(User.id == link.user_id, User.is_active.is_(True)).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Linked user not found or inactive.",
        )
    return user


@router.post("/link-code", status_code=status.HTTP_201_CREATED)
def generate_link_code(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate a one-time 8-character code to link a Telegram chat."""
    code = secrets.token_hex(4).upper()
    link = TelegramLink(user_id=current_user.id, code=code)
    db.add(link)
    db.commit()
    db.refresh(link)
    record_audit(db, current_user.id, "bot.link_code", "telegram_link", link.id)
    return {"code": code}


@router.post("/verify-link")
def verify_link(payload: VerifyLinkRequest, db: Session = Depends(get_db)):
    """Verify one-time code and bind Telegram chat_id to the user account."""
    link = db.query(TelegramLink).filter(TelegramLink.code == payload.code.strip().upper()).first()
    if link is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid link code.")
    if link.is_used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Link code has already been used.",
        )

    link.telegram_chat_id = payload.telegram_chat_id
    link.telegram_username = payload.telegram_username
    link.is_used = True
    link.linked_at = datetime.now(timezone.utc)
    db.commit()

    user = db.query(User).filter(User.id == link.user_id).first()
    record_audit(
        db,
        link.user_id,
        "bot.linked",
        "telegram_link",
        link.id,
        {"chat_id": payload.telegram_chat_id},
    )
    return {"username": user.username, "role": user.role, "linked": True}


@router.get("/by-chat/{chat_id}/datasets")
def bot_datasets(chat_id: str, db: Session = Depends(get_db)):
    """List datasets for a linked Telegram user."""
    _resolve_linked_user(db, chat_id)
    rows = db.query(DatasetRecord).order_by(DatasetRecord.id.desc()).limit(10).all()
    return [
        {
            "id": r.id,
            "dataset_id": r.dataset_id,
            "version": r.version,
            "row_count": r.row_count,
        }
        for r in rows
    ]


@router.post("/by-chat/{chat_id}/run", status_code=status.HTTP_201_CREATED)
def bot_run_job(
    chat_id: str,
    payload: BotRunRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Trigger a training job from a linked Telegram user (admin/ml_engineer only)."""
    user = _resolve_linked_user(db, chat_id)
    if user.role not in {"admin", "ml_engineer"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot start training jobs.",
        )
    job = run_training_job(
        db=db,
        settings=request.app.state.settings,
        user_id=user.id,
        dataset_record_id=payload.dataset_record_id,
        model_type=payload.model_type,
        random_state=payload.random_state,
        model_name=payload.model_name,
    )
    alert = AlertEvent(
        severity="info" if job.status == "succeeded" else "critical",
        category="training",
        message=f"Job #{job.id} ({job.model_type}) finished with status={job.status}, passed_gate={job.passed_gate}",
    )
    db.add(alert)
    db.commit()
    return {"id": job.id, "status": job.status, "passed_gate": job.passed_gate}


@router.get("/by-chat/{chat_id}/status/{job_id}")
def bot_job_status(chat_id: str, job_id: int, db: Session = Depends(get_db)):
    """Get training job status for a linked Telegram user."""
    _resolve_linked_user(db, chat_id)
    job = db.query(TrainingJob).filter(TrainingJob.id == job_id).first()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return {
        "id": job.id,
        "model_type": job.model_type,
        "status": job.status,
        "passed_gate": job.passed_gate,
    }


@router.get("/by-chat/{chat_id}/alerts")
def bot_alerts(chat_id: str, db: Session = Depends(get_db)):
    """Return latest system alerts for a linked Telegram user."""
    _resolve_linked_user(db, chat_id)
    alerts = db.query(AlertEvent).order_by(AlertEvent.id.desc()).limit(10).all()
    return [
        {"id": a.id, "severity": a.severity, "category": a.category, "message": a.message}
        for a in alerts
    ]


@router.get("/by-chat/{chat_id}/history")
def bot_history(chat_id: str, db: Session = Depends(get_db)):
    """Return recent training jobs history for a linked Telegram user."""
    _resolve_linked_user(db, chat_id)
    jobs = db.query(TrainingJob).order_by(TrainingJob.id.desc()).limit(10).all()
    return [
        {
            "id": j.id,
            "model_type": j.model_type,
            "status": j.status,
            "passed_gate": j.passed_gate,
        }
        for j in jobs
    ]


@router.get("/by-chat/{chat_id}/report")
def bot_report(chat_id: str, db: Session = Depends(get_db)):
    """Return platform summary report for a linked Telegram user."""
    _resolve_linked_user(db, chat_id)
    prod = db.query(ModelVersion).filter(ModelVersion.stage == "production").first()
    return {
        "datasets_count": db.query(DatasetRecord).count(),
        "jobs_count": db.query(TrainingJob).count(),
        "models_count": db.query(ModelVersion).count(),
        "production_version": prod.version_number if prod else None,
    }


@router.post("/by-chat/{chat_id}/upload", status_code=status.HTTP_201_CREATED)
async def bot_upload_dataset(
    chat_id: str,
    request: Request,
    file: UploadFile = File(...),
    dataset_id: str = Form("telco_churn"),
    version: str = Form("1.0.0"),
    db: Session = Depends(get_db),
):
    """Upload and version a CSV dataset from a linked Telegram user."""
    user = _resolve_linked_user(db, chat_id)
    if user.role not in {"admin", "ml_engineer"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot upload datasets.",
        )
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .csv files are accepted.",
        )
    raw = await file.read()
    df = pd.read_csv(io.BytesIO(raw))
    record = create_uploaded_dataset(
        db=db,
        settings=request.app.state.settings,
        user_id=user.id,
        df=df,
        dataset_id=dataset_id,
        version=version,
    )
    return {
        "id": record.id,
        "dataset_id": record.dataset_id,
        "version": record.version,
        "row_count": record.row_count,
    }
