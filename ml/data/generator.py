"""Deterministic Telco Customer Churn synthetic dataset generator."""

from __future__ import annotations

import numpy as np
import pandas as pd


def generate_telco_churn(n_samples: int = 1000, random_state: int = 42) -> pd.DataFrame:
    """Generate a reproducible Telco Customer Churn DataFrame with realistic signal."""
    rng = np.random.default_rng(random_state)

    customer_ids = [f"CUST-{i:06d}" for i in range(1, n_samples + 1)]
    gender = rng.choice(["Male", "Female"], size=n_samples)
    senior = rng.choice([0, 1], size=n_samples, p=[0.84, 0.16])
    partner = rng.choice(["Yes", "No"], size=n_samples, p=[0.48, 0.52])
    dependents = rng.choice(["Yes", "No"], size=n_samples, p=[0.30, 0.70])
    phone_service = rng.choice(["Yes", "No"], size=n_samples, p=[0.90, 0.10])
    multiple_lines = np.where(
        phone_service == "No",
        "No phone service",
        rng.choice(["Yes", "No"], size=n_samples, p=[0.45, 0.55]),
    )
    internet_service = rng.choice(
        ["DSL", "Fiber optic", "No"], size=n_samples, p=[0.34, 0.44, 0.22]
    )
    contract = rng.choice(
        ["Month-to-month", "One year", "Two year"],
        size=n_samples,
        p=[0.55, 0.21, 0.24],
    )
    paperless = rng.choice(["Yes", "No"], size=n_samples, p=[0.59, 0.41])
    payment_method = rng.choice(
        [
            "Electronic check",
            "Mailed check",
            "Bank transfer (automatic)",
            "Credit card (automatic)",
        ],
        size=n_samples,
        p=[0.34, 0.23, 0.22, 0.21],
    )

    tenure = rng.integers(1, 73, size=n_samples)
    base_charge = np.where(
        internet_service == "Fiber optic",
        85.0,
        np.where(internet_service == "DSL", 55.0, 22.0),
    )
    monthly_charges = np.round(
        np.clip(base_charge + rng.normal(0.0, 12.0, size=n_samples), 18.0, 130.0), 2
    )
    total_charges = np.round(
        np.maximum(monthly_charges * tenure + rng.normal(0.0, 20.0, size=n_samples), 0.0),
        2,
    )

    logits = (
        -1.2
        + 1.4 * (contract == "Month-to-month").astype(float)
        - 0.9 * (contract == "Two year").astype(float)
        + 0.8 * (internet_service == "Fiber optic").astype(float)
        + 0.025 * (monthly_charges - 60.0)
        - 0.035 * tenure
        + 0.45 * (payment_method == "Electronic check").astype(float)
        + 0.35 * senior.astype(float)
    )
    probs = 1.0 / (1.0 + np.exp(-logits))
    churn = (rng.random(n_samples) < probs).astype(int)

    return pd.DataFrame(
        {
            "customerID": customer_ids,
            "gender": gender,
            "SeniorCitizen": senior,
            "Partner": partner,
            "Dependents": dependents,
            "tenure": tenure,
            "PhoneService": phone_service,
            "MultipleLines": multiple_lines,
            "InternetService": internet_service,
            "Contract": contract,
            "PaperlessBilling": paperless,
            "PaymentMethod": payment_method,
            "MonthlyCharges": monthly_charges,
            "TotalCharges": total_charges,
            "Churn": churn,
        }
    )
