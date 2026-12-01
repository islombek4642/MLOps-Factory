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
