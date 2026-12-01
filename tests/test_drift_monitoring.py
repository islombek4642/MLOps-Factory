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
