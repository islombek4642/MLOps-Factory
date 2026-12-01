from backend.tests.conftest import register_and_login


def test_viewer_cannot_create_dataset_or_job(client):
    viewer_headers = register_and_login(client, "viewer1", role="viewer")

    ds_resp = client.post(
        "/api/v1/datasets",
        json={"dataset_id": "telco_churn", "version": "1.0.0", "n_samples": 100},
        headers=viewer_headers,
    )
    assert ds_resp.status_code == 403

    job_resp = client.post(
        "/api/v1/jobs",
        json={"dataset_record_id": 1, "model_type": "baseline"},
        headers=viewer_headers,
    )
    assert job_resp.status_code == 403


def test_engineer_creates_dataset_profiles_and_runs_training_job(client):
    eng_headers = register_and_login(client, "eng1", role="ml_engineer")

    ds_resp = client.post(
        "/api/v1/datasets",
        json={"dataset_id": "telco_churn", "version": "1.0.0", "n_samples": 400, "random_state": 42},
        headers=eng_headers,
    )
    assert ds_resp.status_code == 201, ds_resp.text
    ds = ds_resp.json()
    assert ds["row_count"] == 400

    list_resp = client.get("/api/v1/datasets", headers=eng_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    prof_resp = client.get(f"/api/v1/datasets/{ds['id']}/profile", headers=eng_headers)
    assert prof_resp.status_code == 200
    assert prof_resp.json()["quality_report"]["is_valid"] is True

    job_resp = client.post(
        "/api/v1/jobs",
        json={"dataset_record_id": ds["id"], "model_type": "gbdt", "random_state": 42},
        headers=eng_headers,
    )
    assert job_resp.status_code == 201, job_resp.text
    job = job_resp.json()
    assert job["status"] == "succeeded"
    assert job["mlflow_run_id"] is not None

    results_resp = client.get(f"/api/v1/jobs/{job['id']}/results", headers=eng_headers)
    assert results_resp.status_code == 200
    assert "val_metrics" in results_resp.json()
    assert results_resp.json()["val_metrics"]["roc_auc"] >= 0.75
