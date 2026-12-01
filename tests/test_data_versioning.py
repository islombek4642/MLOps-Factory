from pathlib import Path
import pandas as pd
import pytest

from ml.data.generator import generate_telco_churn
from ml.data.schema import DatasetValidationError, validate_and_normalize
from ml.data.versioning import compute_quality_report, load_manifest, save_versioned_dataset


def test_generate_and_validate_telco_churn():
    df = generate_telco_churn(n_samples=200, random_state=42)
    clean = validate_and_normalize(df)
    assert len(clean) == 200
    assert set(clean["Churn"].unique()).issubset({0, 1})


def test_validate_rejects_missing_column_and_negative_charges():
    df = generate_telco_churn(n_samples=20, random_state=42)
    with pytest.raises(DatasetValidationError):
        validate_and_normalize(df.drop(columns=["tenure"]))

    bad_df = df.copy()
    bad_df.loc[0, "MonthlyCharges"] = -5.0
    with pytest.raises(DatasetValidationError):
        validate_and_normalize(bad_df)


def test_validate_rejects_invalid_target_values():
    df = generate_telco_churn(n_samples=20, random_state=42)
    df["Churn"] = "Maybe"
    with pytest.raises(DatasetValidationError):
        validate_and_normalize(df)


def test_save_versioned_dataset_creates_deterministic_manifest(tmp_path: Path):
    df = generate_telco_churn(n_samples=100, random_state=42)
    manifest = save_versioned_dataset(
        df=df,
        dataset_id="telco_churn",
        version="1.0.0",
        data_dir=tmp_path / "raw",
        manifests_dir=tmp_path / "manifests",
    )
    manifest_file = tmp_path / "manifests" / "telco_churn_v1.0.0.json"
    assert manifest_file.exists()
    loaded = load_manifest(manifest_file)
    assert loaded["sha256"] == manifest["sha256"]
    assert loaded["row_count"] == 100
    assert loaded["quality_report"]["is_valid"] is True
