"""Dataset quality reporting and SHA-256 manifest versioning."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from ml.data.schema import TARGET_COL, validate_and_normalize


@dataclass(frozen=True)
class DataQualityReport:
    """Summary of dataset quality checks."""

    row_count: int
    duplicate_rows: int
    missing_counts: dict[str, int]
    target_positive_rate: float
    is_valid: bool


def compute_quality_report(df: pd.DataFrame) -> DataQualityReport:
    """Validate dataset and compute quality metrics."""
    clean = validate_and_normalize(df)
    missing_counts = {col: int(clean[col].isna().sum()) for col in clean.columns}
    duplicate_rows = int(clean.duplicated().sum())
    target_rate = float(clean[TARGET_COL].mean())
    return DataQualityReport(
        row_count=int(len(clean)),
        duplicate_rows=duplicate_rows,
        missing_counts=missing_counts,
        target_positive_rate=round(target_rate, 6),
        is_valid=True,
    )


def save_versioned_dataset(
    df: pd.DataFrame,
    dataset_id: str,
    version: str,
    data_dir: Path,
    manifests_dir: Path,
    source: str = "synthetic-telco-churn",
    license_name: str = "CC0-1.0",
) -> dict:
    """Save validated dataset CSV and write its SHA-256 manifest JSON."""
    clean = validate_and_normalize(df)
    quality = compute_quality_report(clean)

    data_dir.mkdir(parents=True, exist_ok=True)
    manifests_dir.mkdir(parents=True, exist_ok=True)

    csv_path = data_dir / f"{dataset_id}_v{version}.csv"
    clean.to_csv(csv_path, index=False)
    sha256 = hashlib.sha256(csv_path.read_bytes()).hexdigest()

    manifest = {
        "dataset_id": dataset_id,
        "version": version,
        "source": source,
        "license": license_name,
        "sha256": sha256,
        "row_count": int(len(clean)),
        "columns": list(clean.columns),
        "csv_path": str(csv_path),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "quality_report": asdict(quality),
    }

    manifest_path = manifests_dir / f"{dataset_id}_v{version}.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def load_manifest(manifest_path: Path) -> dict:
    """Load a dataset version manifest JSON."""
    return json.loads(manifest_path.read_text(encoding="utf-8"))
