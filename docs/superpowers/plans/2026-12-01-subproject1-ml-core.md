# Sub-project 1: MLOps Factory ML Core Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the reproducible ML Core for MLOps Factory: Telco Churn dataset validation & SHA-256 versioning, leakage-free preprocessing, MLflow-tracked baseline & GBDT training, model regression gate, and PSI/KS-test drift monitoring.

**Architecture:** Modular Python package under `ml/` with strict separation between data validation/versioning (`ml/data/`), sklearn preprocessing (`ml/features/`), evaluation & regression gate (`ml/evaluation/`), MLflow-tracked training (`ml/training/`), and drift monitoring (`ml/monitoring/`). All components run natively on Windows + Python 3.14 without Docker using local filesystem/SQLite MLflow storage.

**Tech Stack:** Python 3.14, pandas, numpy, scikit-learn, scipy, mlflow, pytest.

**Spec:** `docs/superpowers/specs/2026-12-01-subproject1-ml-core-design.md`

## Global Constraints

- Runs 100% natively on Windows + Python 3.14+ without Docker.
- No fake/static metrics: all training, evaluation, and drift outputs come from real scikit-learn / scipy / mlflow computations.
- Reproducibility: fixed `random_state=42` default; identical `dataset_version` + `random_state` produces identical `val_roc_auc` and `test_roc_auc`.
- No data leakage: `ColumnTransformer` preprocessor is fitted only on `train_df` inside `sklearn.pipeline.Pipeline`.
- No secrets or raw data committed to Git (`mlruns/`, `data/raw/`, `data/processed/`, `mlflow.db` stay in `.gitignore`).

## Review Focus

- Missing required columns, invalid `Churn` labels (neither 0/1 nor `"Yes"`/`"No"`), or negative/out-of-range numeric values (`tenure`, `MonthlyCharges`, `TotalCharges`) must raise `DatasetValidationError` with a descriptive message.
- Unseen categorical values in `val_df`/`test_df`/`current_df` must not crash `OneHotEncoder` (`handle_unknown="ignore"`).
- Drift PSI calculation when a bin has zero count in reference or current data must not divide by zero or produce `NaN`/`inf` (`epsilon=1e-6`).
- Constant-valued numeric columns in drift detection must not crash quantile binning (`np.quantile` duplicate bin edges handled via `np.unique`).
- Model regression gate must fail (`passed_gate=False`) when `val_roc_auc < 0.75`, `val_f1 < 0.45`, or `val_roc_auc < baseline_roc_auc`.

---

### Task 1: Project Scaffolding, Dataset Schema, Generator & Versioning

**Files:**
- Create: `pyproject.toml`
- Create: `ml/__init__.py`
- Create: `ml/data/__init__.py`
- Create: `ml/data/schema.py`
- Create: `ml/data/generator.py`
- Create: `ml/data/versioning.py`
- Create: `docs/dataset-cards/telco_churn.md`
- Test: `tests/test_data_versioning.py`

**Interfaces:**
- Consumes: none
- Produces:
  - `ml.data.schema.DatasetValidationError(Exception)`
  - `ml.data.schema.NUMERIC_COLS: list[str]`, `CATEGORICAL_COLS: list[str]`, `TARGET_COL: str`, `ID_COL: str`
  - `ml.data.schema.validate_and_normalize(df: pd.DataFrame) -> pd.DataFrame`
  - `ml.data.generator.generate_telco_churn(n_samples: int = 1000, random_state: int = 42) -> pd.DataFrame`
  - `ml.data.versioning.DataQualityReport` (dataclass with `row_count`, `duplicate_rows`, `missing_counts`, `target_positive_rate`, `is_valid`)
  - `ml.data.versioning.compute_quality_report(df: pd.DataFrame) -> DataQualityReport`
  - `ml.data.versioning.save_versioned_dataset(df: pd.DataFrame, dataset_id: str, version: str, data_dir: Path, manifests_dir: Path, source: str = "synthetic-telco-churn", license_name: str = "CC0-1.0") -> dict`
  - `ml.data.versioning.load_manifest(manifest_path: Path) -> dict`

- [ ] **Step 1: Create `pyproject.toml`, package `__init__.py` files, and `docs/dataset-cards/telco_churn.md`**

Create `pyproject.toml` with project metadata (`name = "mlops-factory"`, `requires-python = ">=3.11"`), dependencies (`pandas`, `numpy`, `scikit-learn`, `scipy`, `mlflow`, `pytest`), and `[tool.pytest.ini_options] pythonpath = ["."]`. Create empty `ml/__init__.py` and `ml/data/__init__.py`. Write `docs/dataset-cards/telco_churn.md` documenting source, license, schema, size, and preprocessing rules.

- [ ] **Step 2: Write the failing test in `tests/test_data_versioning.py`**

```python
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
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_data_versioning.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ml.data.generator'`

- [ ] **Step 4: Implement `ml/data/schema.py`, `ml/data/generator.py`, and `ml/data/versioning.py`**

Implement:
- `ml/data/schema.py`: define `ID_COL = "customerID"`, `TARGET_COL = "Churn"`, `NUMERIC_COLS = ["tenure", "MonthlyCharges", "TotalCharges"]`, `CATEGORICAL_COLS = ["gender", "SeniorCitizen", "Partner", "Dependents", "PhoneService", "MultipleLines", "InternetService", "Contract", "PaperlessBilling", "PaymentMethod"]`, `DatasetValidationError`, and `validate_and_normalize(df)` checking required columns, normalizing `"Yes"`/`"No"` to `1`/`0`, validating `Churn` in `{0, 1}`, and enforcing ranges (`0 <= tenure <= 120`, `0 <= MonthlyCharges <= 500`, `0 <= TotalCharges <= 50000`).
- `ml/data/generator.py`: `generate_telco_churn(n_samples=1000, random_state=42)` using `np.random.default_rng(random_state)` to generate realistic correlated Telco Churn rows (higher churn for `Month-to-month` contract, high `MonthlyCharges`, low `tenure`).
- `ml/data/versioning.py`: `DataQualityReport`, `compute_quality_report(df)`, `save_versioned_dataset(...)` (writes CSV to `data_dir/<dataset_id>_v<version>.csv`, computes SHA-256 of the saved CSV bytes, writes manifest JSON to `manifests_dir/<dataset_id>_v<version>.json`), and `load_manifest(manifest_path)`.

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_data_versioning.py -v`
Expected: PASS (4 passed)

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml ml/__init__.py ml/data/__init__.py ml/data/schema.py ml/data/generator.py ml/data/versioning.py docs/dataset-cards/telco_churn.md tests/test_data_versioning.py
git commit -m "feat(ml-data): add Telco Churn schema validation, generator, and SHA-256 versioning"
```

---

### Task 2: Stratified Splitter & Leakage-Free Preprocessing

**Files:**
- Create: `ml/data/splitter.py`
- Create: `ml/features/__init__.py`
- Create: `ml/features/preprocessing.py`
- Test: `tests/test_preprocessing.py`

**Interfaces:**
- Consumes: `ml.data.schema.NUMERIC_COLS`, `CATEGORICAL_COLS`, `TARGET_COL`, `ID_COL`, `validate_and_normalize`
- Produces:
  - `ml.data.splitter.split_dataset(df: pd.DataFrame, test_size: float = 0.15, val_size: float = 0.15, random_state: int = 42) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]`
  - `ml.features.preprocessing.build_preprocessor() -> ColumnTransformer`
  - `ml.features.preprocessing.split_features_target(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]`

- [ ] **Step 1: Write the failing test in `tests/test_preprocessing.py`**

```python
import numpy as np
from ml.data.generator import generate_telco_churn
from ml.data.schema import validate_and_normalize
from ml.data.splitter import split_dataset
from ml.features.preprocessing import build_preprocessor, split_features_target


def test_split_dataset_is_stratified_and_deterministic():
    df = validate_and_normalize(generate_telco_churn(n_samples=400, random_state=42))
    tr1, va1, te1 = split_dataset(df, test_size=0.15, val_size=0.15, random_state=42)
    tr2, va2, te2 = split_dataset(df, test_size=0.15, val_size=0.15, random_state=42)

    assert len(tr1) + len(va1) + len(te1) == 400
    assert tr1["customerID"].tolist() == tr2["customerID"].tolist()
    assert set(tr1["customerID"]).isdisjoint(set(va1["customerID"]))
    assert set(tr1["customerID"]).isdisjoint(set(te1["customerID"]))


def test_preprocessor_handles_unseen_categories_and_missing_values():
    df = validate_and_normalize(generate_telco_churn(n_samples=100, random_state=42))
    train_df, val_df, _ = split_dataset(df, random_state=42)
    X_train, _ = split_features_target(train_df)
    X_val, _ = split_features_target(val_df)

    X_val = X_val.copy()
    X_val.loc[X_val.index[0], "Contract"] = "Five year"
    X_val.loc[X_val.index[1], "MonthlyCharges"] = np.nan

    pre = build_preprocessor()
    pre.fit(X_train)
    transformed = pre.transform(X_val)
    assert transformed.shape[0] == len(X_val)
    assert not np.isnan(transformed).any()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_preprocessing.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ml.data.splitter'`

- [ ] **Step 3: Implement `ml/data/splitter.py`, `ml/features/__init__.py`, and `ml/features/preprocessing.py`**

Implement:
- `split_dataset`: two-step `train_test_split` with `stratify` and `random_state` returning `(train_df, val_df, test_df)` with reset indices.
- `build_preprocessor`: `ColumnTransformer` with numeric pipeline (`SimpleImputer(strategy="median")`, `StandardScaler()`) on `NUMERIC_COLS` and categorical pipeline (`SimpleImputer(strategy="most_frequent")`, `OneHotEncoder(handle_unknown="ignore", sparse_output=False)`) on `CATEGORICAL_COLS`.
- `split_features_target(df)`: returns `(df[NUMERIC_COLS + CATEGORICAL_COLS], df[TARGET_COL])`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_preprocessing.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add ml/data/splitter.py ml/features/__init__.py ml/features/preprocessing.py tests/test_preprocessing.py
git commit -m "feat(ml-features): add stratified splitter and leakage-free ColumnTransformer"
```

---

### Task 3: Evaluation Metrics & Model Regression Gate

**Files:**
- Create: `ml/evaluation/__init__.py`
- Create: `ml/evaluation/evaluator.py`
- Test: `tests/test_evaluation_gate.py`

**Interfaces:**
- Consumes: none
- Produces:
  - `ml.evaluation.evaluator.EvaluationResult` (dataclass: `roc_auc`, `f1`, `precision`, `recall`, `passed_gate`, `gate_reasons`)
  - `ml.evaluation.evaluator.compute_classification_metrics(y_true, y_pred, y_prob) -> dict[str, float]`
  - `ml.evaluation.evaluator.evaluate_and_gate(y_true, y_pred, y_prob, min_roc_auc: float = 0.75, min_f1: float = 0.45, baseline_roc_auc: float | None = None) -> EvaluationResult`

- [ ] **Step 1: Write the failing test in `tests/test_evaluation_gate.py`**

```python
import numpy as np
from ml.evaluation.evaluator import evaluate_and_gate


def test_gate_passes_when_above_thresholds_and_baseline():
    y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    y_prob = np.array([0.1, 0.2, 0.15, 0.3, 0.7, 0.8, 0.85, 0.9])
    y_pred = (y_prob >= 0.5).astype(int)

    res = evaluate_and_gate(y_true, y_pred, y_prob, min_roc_auc=0.75, min_f1=0.45, baseline_roc_auc=0.80)
    assert res.roc_auc == 1.0
    assert res.f1 == 1.0
    assert res.passed_gate is True
    assert res.gate_reasons == []


def test_gate_fails_when_below_threshold_or_baseline():
    y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    y_prob = np.array([0.4, 0.45, 0.55, 0.6, 0.4, 0.45, 0.55, 0.6])
    y_pred = (y_prob >= 0.5).astype(int)

    res = evaluate_and_gate(y_true, y_pred, y_prob, min_roc_auc=0.75, min_f1=0.45, baseline_roc_auc=0.80)
    assert res.passed_gate is False
    assert len(res.gate_reasons) >= 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_evaluation_gate.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ml.evaluation'`

- [ ] **Step 3: Implement `ml/evaluation/__init__.py` and `ml/evaluation/evaluator.py`**

Implement `EvaluationResult`, `compute_classification_metrics` (using `roc_auc_score`, `f1_score`, `precision_score`, `recall_score` with `zero_division=0`), and `evaluate_and_gate` collecting human-readable failure reasons when `roc_auc < min_roc_auc`, `f1 < min_f1`, or `baseline_roc_auc is not None and roc_auc < baseline_roc_auc`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_evaluation_gate.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add ml/evaluation/__init__.py ml/evaluation/evaluator.py tests/test_evaluation_gate.py
git commit -m "feat(ml-eval): add classification metrics and model regression gate"
```

---

### Task 4: Reproducible Training & MLflow Experiment Tracking

**Files:**
- Create: `ml/training/__init__.py`
- Create: `ml/training/config.py`
- Create: `ml/training/trainer.py`
- Test: `tests/test_training_reproducibility.py`

**Interfaces:**
- Consumes: `ml.data.schema.validate_and_normalize`, `ml.data.splitter.split_dataset`, `ml.features.preprocessing.build_preprocessor`, `ml.features.preprocessing.split_features_target`, `ml.evaluation.evaluator.evaluate_and_gate`
- Produces:
  - `ml.training.config.TrainingConfig` (dataclass: `model_type: Literal["baseline", "gbdt"]`, `random_state: int = 42`, `dataset_id: str = "telco_churn"`, `dataset_version: str = "1.0.0"`, `experiment_name: str = "mlops-factory-churn"`, `tracking_uri: str | None = None`, `min_roc_auc: float = 0.75`, `min_f1: float = 0.45`)
  - `ml.training.trainer.TrainingOutput` (dataclass: `run_id`, `model_type`, `val_metrics`, `test_metrics`, `passed_gate`, `gate_reasons`, `pipeline`)
  - `ml.training.trainer.train_and_track(df: pd.DataFrame, config: TrainingConfig, dataset_sha256: str = "", baseline_roc_auc: float | None = None) -> TrainingOutput`

- [ ] **Step 1: Ensure `mlflow` is installed in the Python environment**

Run: `python -m pip install mlflow` (or verify `python -c "import mlflow; print(mlflow.__version__)"`).

- [ ] **Step 2: Write the failing test in `tests/test_training_reproducibility.py`**

```python
from pathlib import Path
import mlflow
from ml.data.generator import generate_telco_churn
from ml.training.config import TrainingConfig
from ml.training.trainer import train_and_track


def test_training_is_reproducible_and_logs_to_mlflow(tmp_path: Path):
    df = generate_telco_churn(n_samples=400, random_state=42)
    tracking_uri = (tmp_path / "mlruns").as_uri()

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
    tracking_uri = (tmp_path / "mlruns").as_uri()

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
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_training_reproducibility.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ml.training'`

- [ ] **Step 4: Implement `ml/training/__init__.py`, `ml/training/config.py`, and `ml/training/trainer.py`**

Implement:
- `TrainingConfig` dataclass.
- `get_git_commit()` helper using `subprocess.check_output(["git", "rev-parse", "--short", "HEAD"])` with `"unknown"` fallback.
- `build_estimator(model_type, random_state)` returning `LogisticRegression(max_iter=1000, random_state=random_state)` for `"baseline"` and `HistGradientBoostingClassifier(random_state=random_state)` for `"gbdt"`.
- `train_and_track`: validates `df`, splits into `train/val/test`, builds `Pipeline([("preprocessor", build_preprocessor()), ("classifier", estimator)])`, fits on `train`, evaluates on `val` and `test`, logs params/tags/metrics/model to MLflow, and returns `TrainingOutput`.

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_training_reproducibility.py -v`
Expected: PASS (2 passed)

- [ ] **Step 6: Commit**

```bash
git add ml/training/__init__.py ml/training/config.py ml/training/trainer.py tests/test_training_reproducibility.py
git commit -m "feat(ml-training): add reproducible training pipeline with MLflow tracking"
```

---

### Task 5: Data & Prediction Drift Monitoring

**Files:**
- Create: `ml/monitoring/__init__.py`
- Create: `ml/monitoring/drift.py`
- Test: `tests/test_drift_monitoring.py`

**Interfaces:**
- Consumes: `ml.data.schema.NUMERIC_COLS`, `CATEGORICAL_COLS`
- Produces:
  - `ml.monitoring.drift.FeatureDrift` (dataclass: `feature`, `kind`, `psi`, `ks_statistic`, `ks_p_value`, `status`)
  - `ml.monitoring.drift.DriftReport` (dataclass: `overall_status`, `max_psi`, `prediction_psi`, `features`)
  - `ml.monitoring.drift.compute_psi(expected: np.ndarray, actual: np.ndarray, bins: int = 10, epsilon: float = 1e-6) -> float`
  - `ml.monitoring.drift.evaluate_drift(reference_df: pd.DataFrame, current_df: pd.DataFrame, reference_probs: np.ndarray | None = None, current_probs: np.ndarray | None = None) -> DriftReport`

- [ ] **Step 1: Write the failing test in `tests/test_drift_monitoring.py`**

```python
import numpy as np
from ml.data.generator import generate_telco_churn
from ml.monitoring.drift import compute_psi, evaluate_drift


def test_compute_psi_handles_zero_bins_and_constant_arrays():
    ref = np.ones(100)
    cur = np.ones(100)
    psi = compute_psi(ref, cur)
    assert psi >= 0.0
    assert not np.isnan(psi)
    assert not np.isinf(psi)


def test_evaluate_drift_ok_vs_critical_on_shifted_data():
    ref_df = generate_telco_churn(n_samples=300, random_state=42)
    same_df = generate_telco_churn(n_samples=300, random_state=99)

    ok_report = evaluate_drift(ref_df, same_df)
    assert ok_report.overall_status == "ok"
    assert ok_report.max_psi < 0.10

    shifted_df = same_df.copy()
    shifted_df["MonthlyCharges"] = shifted_df["MonthlyCharges"] + 150.0
    shifted_df["tenure"] = 1

    crit_report = evaluate_drift(
        ref_df,
        shifted_df,
        reference_probs=np.linspace(0.05, 0.5, 300),
        current_probs=np.linspace(0.6, 0.95, 300),
    )
    assert crit_report.overall_status == "critical"
    assert crit_report.max_psi >= 0.25
    assert crit_report.prediction_psi is not None and crit_report.prediction_psi >= 0.25
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_drift_monitoring.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'ml.monitoring'`

- [ ] **Step 3: Implement `ml/monitoring/__init__.py` and `ml/monitoring/drift.py`**

Implement:
- `compute_psi(expected, actual, bins=10, epsilon=1e-6)`: computes quantile bin edges from `expected`, deduplicates edges with `np.unique`, handles single-edge constant arrays (returns `0.0`), computes histogram proportions clipped with `epsilon`, and returns `sum((actual_pct - expected_pct) * ln(actual_pct / expected_pct))`.
- `compute_categorical_psi(expected_series, actual_series, epsilon=1e-6)`: compares category frequencies across union of categories.
- `evaluate_drift(...)`: computes `FeatureDrift` for each column in `NUMERIC_COLS` (PSI + `scipy.stats.ks_2samp`) and `CATEGORICAL_COLS` (categorical PSI), plus optional `prediction_psi`, and assigns status (`"ok"` if `< 0.10`, `"warning"` if `< 0.25`, `"critical"` if `>= 0.25`).

- [ ] **Step 4: Run test to verify it passes and run full test suite**

Run: `pytest -v`
Expected: PASS (all tests across all 5 test files pass)

- [ ] **Step 5: Commit**

```bash
git add ml/monitoring/__init__.py ml/monitoring/drift.py tests/test_drift_monitoring.py
git commit -m "feat(ml-monitoring): add PSI and KS-test data and prediction drift detection"
```
