import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.tests.conftest import register_and_login


def test_rate_limit_enforced_with_429(tmp_path: Path):
    settings = Settings(
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'rl.db').as_posix()}",
        mlflow_tracking_uri=f"sqlite:///{(tmp_path / 'rl_mlflow.db').as_posix()}",
        jwt_secret_key="test-secret-key-at-least-32-characters-long",
        rate_limit_per_minute=5,
    )
    app = create_app(settings_override=settings)
    with TestClient(app) as c:
        headers = register_and_login(c, "rl_user", role="viewer")
        statuses = [c.get("/api/v1/auth/me", headers=headers).status_code for _ in range(7)]
        assert 429 in statuses


def test_canary_routing_and_prometheus_metrics(client):
    eng_headers = register_and_login(client, "canary_eng", role="ml_engineer")
    admin_headers = register_and_login(client, "canary_admin", role="admin")

    ds = client.post(
        "/api/v1/datasets",
        json={"dataset_id": "telco_churn", "version": "1.0.0", "n_samples": 400, "random_state": 42},
        headers=eng_headers,
    ).json()

    client.post(
        "/api/v1/jobs",
        json={"dataset_record_id": ds["id"], "model_type": "baseline", "random_state": 42},
        headers=eng_headers,
    )
    client.post(
        "/api/v1/jobs",
        json={"dataset_record_id": ds["id"], "model_type": "gbdt", "random_state": 42},
        headers=eng_headers,
    )
    models = client.get("/api/v1/models", headers=admin_headers).json()
    v1, v2 = models[0], models[1]

    client.post(f"/api/v1/models/{v1['id']}/promote", json={"target_stage": "staging"}, headers=admin_headers)
    client.post(f"/api/v1/models/{v1['id']}/promote", json={"target_stage": "production"}, headers=admin_headers)

    # Set 100% canary traffic to v2
    canary_resp = client.post(
        f"/api/v1/models/{v2['id']}/canary",
        json={"traffic_percent": 100},
        headers=admin_headers,
    )
    assert canary_resp.status_code == 200

    pred = client.post(
        "/api/v1/models/route/predict",
        json={
            "customerID": "CANARY-01",
            "tenure": 5,
            "MonthlyCharges": 85.0,
            "TotalCharges": 425.0,
        },
        headers=admin_headers,
    )
    assert pred.status_code == 200
    assert pred.json()["model_id"] == v2["id"]

    metrics_resp = client.get("/api/v1/metrics")
    assert metrics_resp.status_code == 200
    assert "mlops_models_total 2" in metrics_resp.text


def test_load_concurrent_requests_and_sqlite_backup_recovery(tmp_path: Path):
    db_path = tmp_path / "prod.db"
    backup_path = tmp_path / "prod_backup.db"
    settings = Settings(
        app_env="test",
        database_url=f"sqlite:///{db_path.as_posix()}",
        mlflow_tracking_uri=f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}",
        jwt_secret_key="test-secret-key-at-least-32-characters-long",
        data_raw_dir=str(tmp_path / "raw"),
        data_manifests_dir=str(tmp_path / "manifests"),
        rate_limit_per_minute=500,
    )
    app = create_app(settings_override=settings)

    with TestClient(app) as c:
        headers = register_and_login(c, "load_user", role="ml_engineer")
        ds = c.post(
            "/api/v1/datasets",
            json={"dataset_id": "telco_churn", "version": "1.0.0", "n_samples": 100},
            headers=headers,
        ).json()

        # Load test: 20 concurrent GET /datasets requests
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(
                pool.map(
                    lambda _: c.get("/api/v1/datasets", headers=headers).status_code,
                    range(20),
                )
            )
        elapsed = time.perf_counter() - start
        assert all(code == 200 for code in results)
        assert elapsed < 10.0

    # Recovery test: dispose engine, backup DB, wipe DB, restore backup, verify data intact
    app.state.engine.dispose()
    shutil.copy2(db_path, backup_path)
    db_path.unlink()
    shutil.copy2(backup_path, db_path)

    app_restored = create_app(settings_override=settings)
    with TestClient(app_restored) as c2:
        login = c2.post("/api/v1/auth/login", json={"username": "load_user", "password": "Password123!"})
        assert login.status_code == 200
        tok = login.json()["access_token"]
        restored_ds = c2.get("/api/v1/datasets", headers={"Authorization": f"Bearer {tok}"}).json()
        assert len(restored_ds) == 1
        assert restored_ds[0]["id"] == ds["id"]
