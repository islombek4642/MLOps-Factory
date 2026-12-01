"""Dataset creation, CSV upload validation, and profiling service."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.models.entities import DatasetRecord
from backend.app.services.audit_service import record_audit
from ml.data.generator import generate_telco_churn
from ml.data.schema import DatasetValidationError
from ml.data.versioning import load_manifest, save_versioned_dataset


def create_synthetic_dataset(
    db: Session,
    settings: Settings,
    user_id: int,
    dataset_id: str,
    version: str,
    n_samples: int,
    random_state: int,
) -> DatasetRecord:
    """Generate, validate, version, and persist a Telco Churn dataset."""
    df = generate_telco_churn(n_samples=n_samples, random_state=random_state)
    return _persist_dataframe(
        db=db,
        settings=settings,
        user_id=user_id,
        df=df,
        dataset_id=dataset_id,
        version=version,
        source="synthetic-telco-churn",
    )


def create_uploaded_dataset(
    db: Session,
    settings: Settings,
    user_id: int,
    df: pd.DataFrame,
    dataset_id: str,
    version: str,
) -> DatasetRecord:
    """Validate, version, and persist an uploaded CSV DataFrame."""
    return _persist_dataframe(
        db=db,
        settings=settings,
        user_id=user_id,
        df=df,
        dataset_id=dataset_id,
        version=version,
        source="csv-upload",
    )


def _persist_dataframe(
    db: Session,
    settings: Settings,
    user_id: int,
    df: pd.DataFrame,
    dataset_id: str,
    version: str,
    source: str,
) -> DatasetRecord:
    try:
        manifest = save_versioned_dataset(
            df=df,
            dataset_id=dataset_id,
            version=version,
            data_dir=Path(settings.data_raw_dir),
            manifests_dir=Path(settings.data_manifests_dir),
            source=source,
        )
    except DatasetValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    manifest_path = Path(settings.data_manifests_dir) / f"{dataset_id}_v{version}.json"
    record = DatasetRecord(
        dataset_id=manifest["dataset_id"],
        version=manifest["version"],
        sha256=manifest["sha256"],
        row_count=manifest["row_count"],
        csv_path=manifest["csv_path"],
        manifest_path=str(manifest_path),
        quality_report_json=json.dumps(manifest["quality_report"]),
        created_by=user_id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    record_audit(
        db,
        user_id,
        "dataset.create",
        "dataset",
        record.id,
        {"dataset_id": dataset_id, "version": version, "sha256": record.sha256},
    )
    return record


def get_dataset_profile(db: Session, record_id: int) -> dict:
    """Load dataset metadata and manifest profile."""
    record = db.query(DatasetRecord).filter(DatasetRecord.id == record_id).first()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    manifest = load_manifest(Path(record.manifest_path))
    return {
        "id": record.id,
        "dataset_id": record.dataset_id,
        "version": record.version,
        "sha256": record.sha256,
        "row_count": record.row_count,
        "columns": manifest["columns"],
        "quality_report": manifest["quality_report"],
        "created_at": record.created_at,
    }
