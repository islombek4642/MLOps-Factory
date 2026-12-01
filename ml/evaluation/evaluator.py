"""Classification metrics and model regression gate."""

from __future__ import annotations

from dataclasses import dataclass

from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score


@dataclass(frozen=True)
class EvaluationResult:
    """Outcome of model evaluation and regression gate checks."""

    roc_auc: float
    f1: float
    precision: float
    recall: float
    passed_gate: bool
    gate_reasons: list[str]


def compute_classification_metrics(y_true, y_pred, y_prob) -> dict[str, float]:
    """Compute binary classification metrics rounded for clean logging."""
    return {
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 6),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 6),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 6),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 6),
    }


def evaluate_and_gate(
    y_true,
    y_pred,
    y_prob,
    min_roc_auc: float = 0.75,
    min_f1: float = 0.45,
    baseline_roc_auc: float | None = None,
) -> EvaluationResult:
    """Evaluate predictions and verify minimum and baseline regression thresholds."""
    metrics = compute_classification_metrics(y_true, y_pred, y_prob)
    reasons: list[str] = []

    if metrics["roc_auc"] < min_roc_auc:
        reasons.append(
            f"roc_auc {metrics['roc_auc']:.4f} < min_roc_auc {min_roc_auc:.4f}"
        )
    if metrics["f1"] < min_f1:
        reasons.append(f"f1 {metrics['f1']:.4f} < min_f1 {min_f1:.4f}")
    if baseline_roc_auc is not None and metrics["roc_auc"] < baseline_roc_auc:
        reasons.append(
            f"roc_auc {metrics['roc_auc']:.4f} < baseline_roc_auc {baseline_roc_auc:.4f}"
        )

    return EvaluationResult(
        roc_auc=metrics["roc_auc"],
        f1=metrics["f1"],
        precision=metrics["precision"],
        recall=metrics["recall"],
        passed_gate=len(reasons) == 0,
        gate_reasons=reasons,
    )
