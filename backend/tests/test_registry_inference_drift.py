from backend.tests.conftest import register_and_login


def _sample_record(monthly_charges: float = 89.5, tenure: int = 3) -> dict:
    return {
        "customerID": "CUST-TEST-01",
        "gender": "Female",
        "SeniorCitizen": 0,
        "Partner": "No",
        "Dependents": "No",
        "tenure": tenure,
        "PhoneService": "Yes",
        "MultipleLines": "No",
        "InternetService": "Fiber optic",
        "Contract": "Month-to-month",
        "PaperlessBilling": "Yes",
        "PaymentMethod": "Electronic check",
        "MonthlyCharges": monthly_charges,
        "TotalCharges": monthly_charges * max(tenure, 1),
    }


def test_full_registry_promote_rollback_inference_and_drift_flow(client):
    eng_headers = register_and_login(client, "eng_reg", role="ml_engineer")
    admin_headers = register_and_login(client, "admin_reg", role="admin")
    viewer_headers = register_and_login(client, "viewer_reg", role="viewer")

    ds = client.post(
        "/api/v1/datasets",
        json={"dataset_id": "telco_churn", "version": "1.0.0", "n_samples": 450, "random_state": 42},
        headers=eng_headers,
    ).json()

    j1 = client.post(
        "/api/v1/jobs",
        json={"dataset_record_id": ds["id"], "model_type": "baseline", "random_state": 42},
        headers=eng_headers,
    )
    assert j1.status_code == 201
    j2 = client.post(
        "/api/v1/jobs",
        json={"dataset_record_id": ds["id"], "model_type": "gbdt", "random_state": 42},
        headers=eng_headers,
    )
    assert j2.status_code == 201

    models = client.get("/api/v1/models", headers=viewer_headers).json()
    assert len(models) == 2
    v1, v2 = models[0], models[1]
    assert v1["stage"] == "candidate" and v2["stage"] == "candidate"

    # ml_engineer can promote to staging, cannot promote to production
    p_stg = client.post(
        f"/api/v1/models/{v1['id']}/promote",
        json={"target_stage": "staging"},
        headers=eng_headers,
    )
    assert p_stg.status_code == 200
    assert p_stg.json()["stage"] == "staging"

    p_prod_forbidden = client.post(
        f"/api/v1/models/{v1['id']}/promote",
        json={"target_stage": "production"},
        headers=eng_headers,
    )
    assert p_prod_forbidden.status_code == 403

    # admin promotes v1 -> production, then v2 -> staging -> production
    p1 = client.post(
        f"/api/v1/models/{v1['id']}/promote",
        json={"target_stage": "production"},
        headers=admin_headers,
    )
    assert p1.status_code == 200 and p1.json()["stage"] == "production"

    client.post(
        f"/api/v1/models/{v2['id']}/promote",
        json={"target_stage": "staging"},
        headers=admin_headers,
    )
    p2 = client.post(
        f"/api/v1/models/{v2['id']}/promote",
        json={"target_stage": "production"},
        headers=admin_headers,
    )
    assert p2.status_code == 200 and p2.json()["stage"] == "production"

    # Inference on v2
    pred = client.post(
        f"/api/v1/models/{v2['id']}/predict",
        json=_sample_record(),
        headers=viewer_headers,
    )
    assert pred.status_code == 200, pred.text
    pred_data = pred.json()
    assert 0.0 <= pred_data["churn_probability"] <= 1.0
    assert pred_data["predicted_churn"] in {0, 1}

    # Rollback to v1
    rb_forbidden = client.post(f"/api/v1/models/{v1['id']}/rollback", headers=eng_headers)
    assert rb_forbidden.status_code == 403

    rb = client.post(f"/api/v1/models/{v1['id']}/rollback", headers=admin_headers)
    assert rb.status_code == 200 and rb.json()["stage"] == "production"

    health = client.get("/api/v1/health").json()
    assert health["production_model_id"] == v1["id"]

    # Drift check with shifted MonthlyCharges
    shifted_records = [_sample_record(monthly_charges=450.0, tenure=1) for _ in range(10)]
    drift = client.post(
        "/api/v1/monitoring/drift",
        json={"dataset_record_id": ds["id"], "records": shifted_records},
        headers=eng_headers,
    )
    assert drift.status_code == 200, drift.text
    assert drift.json()["overall_status"] == "critical"
