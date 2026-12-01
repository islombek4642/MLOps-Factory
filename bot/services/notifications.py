"""MLOps hodisalari uchun Telegram xabarnoma formatlagichlari."""

from __future__ import annotations


def format_training_alert(job_id: int, model_type: str, passed_gate: bool) -> str:
    """Training yakunlangani haqidagi ogohlantirishni formatlash."""
    gate_str = "O‘TDI" if passed_gate else "O‘TMADI"
    return f"O‘qitish vazifasi #{job_id} ({model_type}): holat=muvaffaqiyatli, gate={gate_str}"


def format_deploy_alert(model_name: str, version: int, stage: str) -> str:
    """Model bosqichi o‘zgargani haqidagi xabarni formatlash."""
    return f"Model Registry: {model_name} v{version} -> {stage} bosqichiga o‘tkazildi"


def format_drift_alert(status: str, max_psi: float) -> str:
    """Drift chegarasi oshgani haqidagi xabarni formatlash."""
    return f"Drift ogohlantirishi [{status.upper()}]: max_psi={max_psi:.4f}"
