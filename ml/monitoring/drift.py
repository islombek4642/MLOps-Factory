"""Data drift (PSI, KS-test) and prediction drift monitoring."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from ml.data.schema import CATEGORICAL_COLS, NUMERIC_COLS

WARNING_PSI = 0.10
CRITICAL_PSI = 0.25


@dataclass(frozen=True)
class FeatureDrift:
    """Drift statistics for a single feature."""

    feature: str
    kind: str
    psi: float
    ks_statistic: float | None
    ks_p_value: float | None
    status: str


@dataclass(frozen=True)
class DriftReport:
    """Aggregated drift report across features and optional predictions."""

    overall_status: str
    max_psi: float
    prediction_psi: float | None
    features: list[FeatureDrift]


def _psi_status(psi: float) -> str:
    if psi >= CRITICAL_PSI:
        return "critical"
    if psi >= WARNING_PSI:
        return "warning"
    return "ok"


def compute_psi(
    expected: np.ndarray,
    actual: np.ndarray,
    bins: int = 10,
    epsilon: float = 1e-6,
) -> float:
    """Compute Population Stability Index (PSI) for numeric arrays."""
    exp = np.asarray(expected, dtype=float)
    act = np.asarray(actual, dtype=float)
    exp = exp[~np.isnan(exp)]
    act = act[~np.isnan(act)]
    if len(exp) == 0 or len(act) == 0:
        return 0.0

    quantiles = np.linspace(0.0, 1.0, bins + 1)
    edges = np.unique(np.quantile(exp, quantiles))
    if len(edges) < 2:
        return 0.0

    edges[0] = -np.inf
    edges[-1] = np.inf

    exp_counts, _ = np.histogram(exp, bins=edges)
    act_counts, _ = np.histogram(act, bins=edges)

    exp_pct = np.clip(exp_counts / len(exp), epsilon, None)
    act_pct = np.clip(act_counts / len(act), epsilon, None)
    return round(float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct))), 6)


def compute_categorical_psi(
    expected: pd.Series,
    actual: pd.Series,
    epsilon: float = 1e-6,
) -> float:
    """Compute PSI for categorical series across the union of observed categories."""
    exp_counts = expected.astype(str).value_counts(normalize=True)
    act_counts = actual.astype(str).value_counts(normalize=True)
    categories = sorted(set(exp_counts.index).union(set(act_counts.index)))
    if not categories:
        return 0.0

    psi = 0.0
    for cat in categories:
        e = max(float(exp_counts.get(cat, 0.0)), epsilon)
        a = max(float(act_counts.get(cat, 0.0)), epsilon)
        psi += (a - e) * float(np.log(a / e))
    return round(float(psi), 6)


def evaluate_drift(
    reference_df: pd.DataFrame,
    current_df: pd.DataFrame,
    reference_probs: np.ndarray | None = None,
    current_probs: np.ndarray | None = None,
) -> DriftReport:
    """Evaluate feature-level and prediction-level drift against a reference dataset."""
    features: list[FeatureDrift] = []

    for col in NUMERIC_COLS:
        if col in reference_df.columns and col in current_df.columns:
            ref_vals = pd.to_numeric(reference_df[col], errors="coerce").dropna().to_numpy()
            cur_vals = pd.to_numeric(current_df[col], errors="coerce").dropna().to_numpy()
            psi = compute_psi(ref_vals, cur_vals)
            ks_res = ks_2samp(ref_vals, cur_vals) if len(ref_vals) > 0 and len(cur_vals) > 0 else None
            features.append(
                FeatureDrift(
                    feature=col,
                    kind="numeric",
                    psi=psi,
                    ks_statistic=round(float(ks_res.statistic), 6) if ks_res else None,
                    ks_p_value=round(float(ks_res.pvalue), 6) if ks_res else None,
                    status=_psi_status(psi),
                )
            )

    for col in CATEGORICAL_COLS:
        if col in reference_df.columns and col in current_df.columns:
            psi = compute_categorical_psi(reference_df[col], current_df[col])
            features.append(
                FeatureDrift(
                    feature=col,
                    kind="categorical",
                    psi=psi,
                    ks_statistic=None,
                    ks_p_value=None,
                    status=_psi_status(psi),
                )
            )

    prediction_psi: float | None = None
    if reference_probs is not None and current_probs is not None:
        prediction_psi = compute_psi(reference_probs, current_probs)

    all_psis = [f.psi for f in features]
    if prediction_psi is not None:
        all_psis.append(prediction_psi)

    max_psi = max(all_psis) if all_psis else 0.0
    return DriftReport(
        overall_status=_psi_status(max_psi),
        max_psi=round(float(max_psi), 6),
        prediction_psi=prediction_psi,
        features=features,
    )
