# Sub-project 2: MLOps Factory Backend API & Model Registry Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the FastAPI backend for MLOps Factory with JWT/bcrypt auth, RBAC, dataset upload/profiling, training job orchestration, MLflow-backed model registry (`candidate -> staging -> production` + `rollback`), real inference, drift monitoring, and audit logging.

**Architecture:** Modular FastAPI application under `backend/app/` (`core/`, `models/`, `schemas/`, `services/`, `api/v1/`) backed by SQLAlchemy + SQLite (compatible with PostgreSQL) and directly integrating Sub-project 1 (`ml/`). All endpoints enforce RBAC on the backend and write sensitive mutations to `AuditLog`.

**Tech Stack:** Python 3.14, FastAPI, Pydantic v2, pydantic-settings, SQLAlchemy 2, PyJWT, bcrypt, httpx, pytest.

**Spec:** `docs/superpowers/specs/2026-12-01-subproject2-backend-registry-design.md`

## Global Constraints

- Runs natively on Windows + Python 3.14 without Docker (`sqlite:///./mlops_factory.db`).
- Passwords hashed with `bcrypt` directly (minimum 8 chars); JWT access + refresh tokens via `PyJWT`.
- Backend enforces RBAC (`viewer`, `ml_engineer`, `admin`) — never trust client-side checks.
- Models with `passed_gate == False` cannot be promoted to `staging` or `production` (`400 Bad Request`).
- No real secrets committed to Git; all test suites (`tests/` and `backend/tests/`) must pass.

## Review Focus

- `viewer` calling `POST /api/v1/jobs`, `POST /api/v1/datasets`, or `POST /api/v1/models/{id}/rollback` must receive `403 Forbidden`.
- `ml_engineer` trying to promote `staging -> production` or `rollback` must receive `403 Forbidden`.
- Promoting a model to `production` must atomically demote any existing `production` model of the same name to `archived`.
- Rolling back to an earlier model version must demote the current `production` model to `archived` and restore the target version to `production` with an `AuditLog` entry.
- Inference (`POST /api/v1/models/{id}/predict`) on a missing model or malformed payload must return `404` / `422` cleanly without exposing stack traces.

---

### Task 1: Backend Core, Auth/RBAC, AuditLog & Health API

**Files:**
- Modify: `pyproject.toml` (add backend dependencies + `testpaths = ["tests", "backend/tests"]`)
- Create: `backend/__init__.py`, `backend/app/__init__.py`, `backend/app/core/__init__.py`, `backend/app/models/__init__.py`, `backend/app/schemas/__init__.py`, `backend/app/services/__init__.py`, `backend/app/api/__init__.py`, `backend/app/api/v1/__init__.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/database.py`
- Create: `backend/app/core/security.py`
- Create: `backend/app/models/entities.py`
- Create: `backend/app/schemas/api_schemas.py`
- Create: `backend/app/services/audit_service.py`
- Create: `backend/app/api/v1/auth.py`
- Create: `backend/app/api/v1/health.py`
- Create: `backend/app/api/v1/router.py`
- Create: `backend/app/main.py`
- Create: `backend/tests/conftest.py`
- Test: `backend/tests/test_auth_rbac.py`

**Interfaces:**
- Consumes: none
- Produces:
  - `backend.app.core.config.Settings`, `get_settings()`
  - `backend.app.core.database.Base`, `get_db()`, `init_db(engine)`
  - `backend.app.core.security.hash_password`, `verify_password`, `create_token`, `decode_token`, `get_current_user`, `require_roles(*roles)`
  - `backend.app.models.entities`: `User`, `AuditLog`, `DatasetRecord`, `TrainingJob`, `ModelVersion`
  - `backend.app.services.audit_service.record_audit(db, user_id, action, resource_type, resource_id, details)`
  - `backend.app.main.create_app(settings_override: Settings | None = None) -> FastAPI`

- [ ] **Step 1: Install `pyjwt` and update `pyproject.toml`**

Run: `python -m pip install pyjwt` and update `pyproject.toml` to include `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic-settings`, `pyjwt`, `bcrypt`, `httpx`, `python-multipart` and `testpaths = ["tests", "backend/tests"]`.

- [ ] **Step 2: Write `backend/tests/conftest.py` and failing `backend/tests/test_auth_rbac.py`**

```python
def test_register_login_and_refresh_tokens(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"username": "alice", "email": "alice@example.com", "password": "Password123!", "role": "ml_engineer"},
    )
    assert reg.status_code == 201
    login = client.post("/api/v1/auth/login", json={"username": "alice", "password": "Password123!"})
    assert login.status_code == 200
    tokens = login.json()
    assert "access_token" in tokens and "refresh_token" in tokens
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    assert "access_token" in refreshed.json()
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest backend/tests/test_auth_rbac.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'backend'`

- [ ] **Step 4: Implement core, models, schemas, audit service, auth/health routers, and `create_app`**

Implement all files listed in Task 1. Ensure `User`, `AuditLog`, `DatasetRecord`, `TrainingJob`, `ModelVersion` are all defined in `entities.py` so `init_db()` creates the full schema.

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest backend/tests/test_auth_rbac.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml backend/
git commit -m "feat(backend-core): add FastAPI app, SQLAlchemy models, JWT/bcrypt auth, RBAC, and health"
```

---

### Task 2: Datasets API & Training Jobs Orchestration

**Files:**
- Create: `backend/app/services/dataset_service.py`
- Create: `backend/app/services/job_service.py`
- Create: `backend/app/api/v1/datasets.py`
- Create: `backend/app/api/v1/jobs.py`
- Modify: `backend/app/api/v1/router.py` (register datasets and jobs routers)
- Test: `backend/tests/test_datasets_jobs.py`

**Interfaces:**
- Consumes: `ml.data.generator.generate_telco_churn`, `ml.data.versioning.save_versioned_dataset`, `ml.data.versioning.load_manifest`, `ml.training.config.TrainingConfig`, `ml.training.trainer.train_and_track`, `backend.app.core.security.require_roles`, `backend.app.services.audit_service.record_audit`
- Produces:
  - `POST /api/v1/datasets` (supports JSON synthetic generation or CSV multipart upload)
  - `GET /api/v1/datasets`, `GET /api/v1/datasets/{id}/profile`
  - `POST /api/v1/jobs`, `GET /api/v1/jobs/{id}`, `GET /api/v1/jobs/{id}/results`

- [ ] **Step 1: Write failing tests in `backend/tests/test_datasets_jobs.py`**

Test:
- `viewer` gets `403` on `POST /api/v1/datasets` and `POST /api/v1/jobs`.
- `ml_engineer` creates a versioned dataset (`POST /api/v1/datasets`), fetches its profile (`GET /api/v1/datasets/{id}/profile`), launches a training job (`POST /api/v1/jobs`), polls `GET /api/v1/jobs/{id}` and `GET /api/v1/jobs/{id}/results`, and verifies a `candidate` `ModelVersion` is created in `GET /api/v1/models`.

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_datasets_jobs.py -v`
Expected: FAIL (404 Not Found on `/api/v1/datasets`)

- [ ] **Step 3: Implement `dataset_service.py`, `job_service.py`, `datasets.py`, `jobs.py`, and wire into `router.py`**

Implement synchronous/background execution cleanly so `TestClient` completes jobs deterministically and stores `metrics_json`, `mlflow_run_id`, `passed_gate`, and creates a `ModelVersion` (`stage="candidate"`) with incrementing `version_number`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest backend/tests/test_datasets_jobs.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/dataset_service.py backend/app/services/job_service.py backend/app/api/v1/datasets.py backend/app/api/v1/jobs.py backend/app/api/v1/router.py backend/tests/test_datasets_jobs.py
git commit -m "feat(backend-jobs): add dataset versioning API and training job orchestration"
```

---

### Task 3: Model Registry (Promote & Rollback), Inference & Drift Monitoring API

**Files:**
- Create: `backend/app/services/registry_service.py`
- Create: `backend/app/services/inference_service.py`
- Create: `backend/app/services/drift_service.py`
- Create: `backend/app/api/v1/models.py`
- Create: `backend/app/api/v1/monitoring.py`
- Modify: `backend/app/api/v1/router.py` (register models and monitoring routers)
- Test: `backend/tests/test_registry_inference_drift.py`

**Interfaces:**
- Consumes: `ml.monitoring.drift.evaluate_drift`, `mlflow.sklearn.load_model`, `backend.app.models.entities.ModelVersion`, `backend.app.services.audit_service.record_audit`
- Produces:
  - `GET /api/v1/models`
  - `POST /api/v1/models/{id}/promote` (`target_stage`: `"staging"` | `"production"`)
  - `POST /api/v1/models/{id}/rollback`
  - `POST /api/v1/models/{id}/predict`
  - `POST /api/v1/monitoring/drift`

- [ ] **Step 1: Write failing tests in `backend/tests/test_registry_inference_drift.py`**

Test full lifecycle:
- Create dataset + run 2 training jobs (`baseline` and `gbdt`) -> 2 `candidate` models (`v1`, `v2`).
- `ml_engineer` promotes `v1` to `staging` (succeeds), tries to promote `v1` to `production` (`403 Forbidden`).
- `admin` promotes `v1` to `production`, then promotes `v2` to `production` -> `v1` becomes `archived`, `v2` becomes `production`.
- `POST /api/v1/models/{v2_id}/predict` returns real `churn_probability` (0..1) and `predicted_churn` (0 or 1).
- `admin` rolls back to `v1` (`POST /api/v1/models/{v1_id}/rollback`) -> `v1` is `production`, `v2` is `archived`.
- `POST /api/v1/monitoring/drift` with shifted feature values returns `overall_status == "critical"`.

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_registry_inference_drift.py -v`
Expected: FAIL (404 Not Found on `/api/v1/models`)

- [ ] **Step 3: Implement `registry_service.py`, `inference_service.py`, `drift_service.py`, `models.py`, `monitoring.py`, and wire into `router.py`**

- [ ] **Step 4: Run full test suite (`pytest -v`) to verify all ML + Backend tests pass**

Run: `pytest -v`
Expected: PASS (all tests across `tests/` and `backend/tests/`)

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/registry_service.py backend/app/services/inference_service.py backend/app/services/drift_service.py backend/app/api/v1/models.py backend/app/api/v1/monitoring.py backend/app/api/v1/router.py backend/tests/test_registry_inference_drift.py
git commit -m "feat(backend-registry): add model registry, rollback, inference, and drift endpoints"
```
