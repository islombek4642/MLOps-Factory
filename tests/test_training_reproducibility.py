from pathlib import Path
import mlflow

from ml.data.generator import generate_telco_churn
from ml.training.config import TrainingConfig
from ml.training.trainer import train_and_track


def test_training_is_reproducible_and_logs_to_mlflow(tmp_path: Path):
    df = generate_telco_churn(n_samples=400, random_state=42)
    tracking_uri = f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}"

    cfg = TrainingConfig(
        model_type="baseline",
        random_state=42,
        tracking_uri=tracking_uri,
    )
    out1 = train_and_track(df, cfg, dataset_sha256="abc123")
    out2 = train_and_track(df, cfg, dataset_sha256="abc123")

    assert out1.val_metrics["roc_auc"] == out2.val_metrics["roc_auc"]
    assert out1.test_metrics["roc_auc"] == out2.test_metrics["roc_auc"]
    assert out1.run_id != out2.run_id

    client = mlflow.tracking.MlflowClient(tracking_uri=tracking_uri)
    run = client.get_run(out1.run_id)
    assert run.data.tags["dataset_version"] == "1.0.0"
    assert run.data.tags["dataset_sha256"] == "abc123"
    assert "git_commit" in run.data.tags
    assert "val_roc_auc" in run.data.metrics


def test_gbdt_model_beats_or_meets_gate(tmp_path: Path):
    df = generate_telco_churn(n_samples=600, random_state=42)
    tracking_uri = f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}"

    baseline_out = train_and_track(
        df,
        TrainingConfig(model_type="baseline", random_state=42, tracking_uri=tracking_uri),
    )
    gbdt_out = train_and_track(
        df,
        TrainingConfig(model_type="gbdt", random_state=42, tracking_uri=tracking_uri),
        baseline_roc_auc=baseline_out.val_metrics["roc_auc"],
    )
    assert gbdt_out.val_metrics["roc_auc"] >= 0.75
