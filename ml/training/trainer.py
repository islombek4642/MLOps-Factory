"""Reproducible training pipeline with MLflow experiment tracking."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from ml.data.schema import validate_and_normalize
from ml.data.splitter import split_dataset
from ml.evaluation.evaluator import compute_classification_metrics, evaluate_and_gate
from ml.features.preprocessing import build_preprocessor, split_features_target
from ml.training.config import TrainingConfig


@dataclass
class TrainingOutput:
    """Result of a tracked training run."""

    run_id: str
    model_type: str
    val_metrics: dict[str, float]
    test_metrics: dict[str, float]
    passed_gate: bool
    gate_reasons: list[str]
    pipeline: Pipeline


def get_git_commit() -> str:
    """Return current short git commit hash, or 'unknown' if unavailable."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return out.strip() or "unknown"
    except Exception:
        return "unknown"


def build_estimator(model_type: str, random_state: int):
    """Instantiate baseline or GBDT estimator with fixed seed."""
    if model_type == "baseline":
        return LogisticRegression(max_iter=1000, random_state=random_state)
    if model_type == "gbdt":
        return HistGradientBoostingClassifier(random_state=random_state)
    raise ValueError(f"Unsupported model_type: {model_type}")


def train_and_track(
    df: pd.DataFrame,
    config: TrainingConfig,
    dataset_sha256: str = "",
    baseline_roc_auc: float | None = None,
) -> TrainingOutput:
    """Validate, split, train, evaluate, gate, and log run to MLflow."""
    clean_df = validate_and_normalize(df)
    train_df, val_df, test_df = split_dataset(
        clean_df, test_size=0.15, val_size=0.15, random_state=config.random_state
    )

    X_train, y_train = split_features_target(train_df)
    X_val, y_val = split_features_target(val_df)
    X_test, y_test = split_features_target(test_df)

    pipeline = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            ("classifier", build_estimator(config.model_type, config.random_state)),
        ]
    )
    pipeline.fit(X_train, y_train)

    val_prob = pipeline.predict_proba(X_val)[:, 1]
    val_pred = (val_prob >= 0.5).astype(int)
    val_eval = evaluate_and_gate(
        y_val,
        val_pred,
        val_prob,
        min_roc_auc=config.min_roc_auc,
        min_f1=config.min_f1,
        baseline_roc_auc=baseline_roc_auc,
    )

    test_prob = pipeline.predict_proba(X_test)[:, 1]
    test_pred = (test_prob >= 0.5).astype(int)
    test_metrics = compute_classification_metrics(y_test, test_pred, test_prob)

    val_metrics = {
        "roc_auc": val_eval.roc_auc,
        "f1": val_eval.f1,
        "precision": val_eval.precision,
        "recall": val_eval.recall,
    }

    tracking_uri = config.tracking_uri or f"sqlite:///{Path('mlflow.db').resolve().as_posix()}"
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(config.experiment_name)

    with mlflow.start_run(run_name=f"{config.model_type}-v{config.dataset_version}") as run:
        mlflow.set_tags(
            {
                "dataset_id": config.dataset_id,
                "dataset_version": config.dataset_version,
                "dataset_sha256": dataset_sha256,
                "git_commit": get_git_commit(),
                "model_type": config.model_type,
                "passed_gate": str(val_eval.passed_gate),
            }
        )
        mlflow.log_params(
            {
                "model_type": config.model_type,
                "random_state": config.random_state,
                "dataset_version": config.dataset_version,
                "train_rows": len(train_df),
                "val_rows": len(val_df),
                "test_rows": len(test_df),
            }
        )
        mlflow.log_metrics(
            {
                "val_roc_auc": val_eval.roc_auc,
                "val_f1": val_eval.f1,
                "val_precision": val_eval.precision,
                "val_recall": val_eval.recall,
                "test_roc_auc": test_metrics["roc_auc"],
                "test_f1": test_metrics["f1"],
            }
        )
        mlflow.sklearn.log_model(
            pipeline,
            name="model",
            serialization_format=mlflow.sklearn.SERIALIZATION_FORMAT_CLOUDPICKLE,
        )
        run_id = run.info.run_id

    return TrainingOutput(
        run_id=run_id,
        model_type=config.model_type,
        val_metrics=val_metrics,
        test_metrics=test_metrics,
        passed_gate=val_eval.passed_gate,
        gate_reasons=val_eval.gate_reasons,
        pipeline=pipeline,
    )
