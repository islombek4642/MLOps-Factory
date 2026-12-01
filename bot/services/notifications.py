"""Alert message formatters for MLOps lifecycle events."""

from __future__ import annotations


def format_training_alert(job_id: int, model_type: str, passed_gate: bool) -> str:
    """Format training job completion notification."""
    gate_str = "PASSED" if passed_gate else "FAILED GATE"
    return f"Training Job #{job_id} ({model_type}): status=succeeded, gate={gate_str}"


def format_deploy_alert(model_name: str, version: int, stage: str) -> str:
    """Format model promotion or rollback notification."""
    return f"Model Registry: {model_name} v{version} -> {stage}"


def format_drift_alert(status: str, max_psi: float) -> str:
    """Format drift threshold notification."""
    return f"Drift Alert [{status.upper()}]: max_psi={max_psi:.4f}"
