import numpy as np

from ml.evaluation.evaluator import evaluate_and_gate


def test_gate_passes_when_above_thresholds_and_baseline():
    y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    y_prob = np.array([0.1, 0.2, 0.15, 0.3, 0.7, 0.8, 0.85, 0.9])
    y_pred = (y_prob >= 0.5).astype(int)

    res = evaluate_and_gate(
        y_true, y_pred, y_prob, min_roc_auc=0.75, min_f1=0.45, baseline_roc_auc=0.80
    )
    assert res.roc_auc == 1.0
    assert res.f1 == 1.0
    assert res.passed_gate is True
    assert res.gate_reasons == []


def test_gate_fails_when_below_threshold_or_baseline():
    y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    y_prob = np.array([0.4, 0.45, 0.55, 0.6, 0.4, 0.45, 0.55, 0.6])
    y_pred = (y_prob >= 0.5).astype(int)

    res = evaluate_and_gate(
        y_true, y_pred, y_prob, min_roc_auc=0.75, min_f1=0.45, baseline_roc_auc=0.80
    )
    assert res.passed_gate is False
    assert len(res.gate_reasons) >= 1
