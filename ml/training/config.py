"""Training configuration dataclass."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class TrainingConfig:
    """Configuration for reproducible model training and tracking."""

    model_type: Literal["baseline", "gbdt"] = "baseline"
    random_state: int = 42
    dataset_id: str = "telco_churn"
    dataset_version: str = "1.0.0"
    experiment_name: str = "mlops-factory-churn"
    tracking_uri: str | None = None
    min_roc_auc: float = 0.75
    min_f1: float = 0.45
