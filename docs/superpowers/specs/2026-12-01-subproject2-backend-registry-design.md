# Sub-loyiha 2: MLOps Factory — Backend API, Auth/RBAC, Model Registry & Inference Spetsifikatsiyasi

**Sana:** 2026-12-01  
**Loyiha:** 11. MLOps Factory — Model hayotiy siklini boshqarish platformasi  
**Muhit:** Windows, Python 3.14+, Docker'siz lokal ishga tushirish (SQLite + SQLAlchemy)

---

## 1. Maqsad va Qamrov

Sub-loyiha 2 **MLOps Factory** platformasining FastAPI backend qismini quradi va Sub-loyiha 1 (`ml/`) bilan to‘liq bog‘laydi:
1. Foydalanuvchi autentifikatsiyasi (`bcrypt`, JWT `access` / `refresh`) va **RBAC** (`admin`, `ml_engineer`, `viewer`).
2. Dataset yuklash/yaratish, profiling va versiyalash API (`ml.data.versioning` orqali).
3. Training job orkestratsiyasi (`ml.training.trainer.train_and_track`), holat kuzatuvi va avtomatik `candidate` model ro‘yxatga olish.
4. **Model Registry** (`candidate` → `staging` → `production` → `archived`), approval workflow va `rollback`.
5. Real **Inference API** (`POST /api/v1/models/{id}/predict`) va **Drift Monitoring API** (`POST /api/v1/monitoring/drift`).
6. Muhim amallar uchun `AuditLog` va `GET /api/v1/health`.

---

## 2. Arxitektura va Papkalar Tuzilmasi

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                # FastAPI ilova, lifespan, routerlar
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py          # Settings (env orqali)
│   │   ├── database.py        # SQLAlchemy engine, SessionLocal, Base
│   │   └── security.py        # bcrypt hash/verify, JWT create/decode, RBAC dependencies
│   ├── models/
│   │   ├── __init__.py
│   │   └── entities.py        # User, AuditLog, DatasetRecord, TrainingJob, ModelVersion
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── api_schemas.py     # Pydantic v2 request/response modellari
│   ├── services/
│   │   ├── __init__.py
│   │   ├── audit_service.py   # AuditLog yozish
│   │   ├── dataset_service.py # CSV/sintetik dataset saqlash va profil
│   │   ├── job_service.py     # TrainingJob ishga tushirish va ModelVersion yaratish
│   │   ├── registry_service.py# Promote (candidate->staging->production) va rollback
│   │   ├── inference_service.py# MLflow dan model yuklash va predict
│   │   └── drift_service.py   # Reference vs current drift baholash
│   └── api/
│       ├── __init__.py
│       └── v1/
│           ├── __init__.py
│           ├── router.py      # /api/v1 umumiy router
│           ├── auth.py        # /auth/register, /auth/login, /auth/refresh
│           ├── datasets.py    # /datasets, /datasets/{id}/profile
│           ├── jobs.py        # /jobs, /jobs/{id}, /jobs/{id}/results
│           ├── models.py      # /models, /models/{id}/promote, /rollback, /predict
│           ├── monitoring.py  # /monitoring/drift
│           └── health.py      # /health
└── tests/
    ├── conftest.py            # Test DB, TestClient, auth helperlar
    ├── test_auth_rbac.py      # Register, login, refresh, RBAC 403/401 testlar
    ├── test_datasets_jobs.py  # Dataset upload/profile, training job -> candidate model
    └── test_registry_inference_drift.py # Promote, rollback, predict, drift, health
```

---

## 3. Ma’lumotlar Bazasi Modellari (`backend/app/models/entities.py`)

- `User`: `id`, `username` (unique), `email` (unique), `hashed_password`, `role` (`admin` | `ml_engineer` | `viewer`), `is_active`, `created_at`.
- `AuditLog`: `id`, `user_id`, `action`, `resource_type`, `resource_id`, `details_json`, `created_at`.
- `DatasetRecord`: `id`, `dataset_id`, `version`, `sha256`, `row_count`, `csv_path`, `manifest_path`, `quality_report_json`, `created_by`, `created_at`.
- `TrainingJob`: `id`, `dataset_record_id`, `model_type`, `random_state`, `status` (`queued` | `running` | `succeeded` | `failed`), `mlflow_run_id`, `metrics_json`, `passed_gate`, `error_message`, `created_by`, `created_at`, `finished_at`.
- `ModelVersion`: `id`, `name`, `version_number`, `stage` (`candidate` | `staging` | `production` | `archived`), `mlflow_run_id`, `dataset_version`, `git_commit`, `metrics_json`, `passed_gate`, `created_by`, `approved_by`, `created_at`.

---

## 4. Xavfsizlik va RBAC Qoidalari

- Parollar `bcrypt` bilan xeshlanadi (kamida 8 belgili parol talabi).
- JWT `access` (30 daqiqa) va `refresh` (7 kun) tokenlari `HS256` (yoki `SECRET_KEY` env orqali).
- **Ruxsatlar matritsasi:**
  - `viewer`: `GET /datasets*`, `GET /jobs*`, `GET /models`, `POST /models/{id}/predict`, `GET /health`.
  - `ml_engineer`: `viewer` ruxsatlari + `POST /datasets`, `POST /jobs`, `POST /models/{id}/promote` (faqat `candidate -> staging`), `POST /monitoring/drift`.
  - `admin`: barcha ruxsatlar + `POST /models/{id}/promote` (`staging -> production`), `POST /models/{id}/rollback`.
- `passed_gate == False` bo‘lgan model `staging` yoki `production` ga ko‘tarila olmaydi (`400 Bad Request`).

---

## 5. Qabul Mezonlari

1. Barcha `backend/tests/` va `tests/` testlari `pytest -v` da **100% muvaffaqiyatli** o‘tadi.
2. `viewer` foydalanuvchisi `POST /api/v1/jobs` yoki `POST /api/v1/models/{id}/rollback` chaqirganda `403 Forbidden` oladi.
3. Haqiqiy `POST /api/v1/datasets` → `POST /api/v1/jobs` → `candidate` model → `staging` → `production` → `POST /api/v1/models/{id}/predict` → `rollback` to‘liq ishlaydi va `AuditLog` da qayd etiladi.
4. `.env.example` fayli yaratilgan, haqiqiy secretlar kodga yozilmagan.
