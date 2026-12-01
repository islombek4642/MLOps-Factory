"""Pydantic v2 request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["admin", "ml_engineer", "viewer"] = "viewer"


class LoginRequest(BaseModel):
    username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class DatasetCreateRequest(BaseModel):
    dataset_id: str = "telco_churn"
    version: str = "1.0.0"
    n_samples: int = Field(default=500, ge=50, le=50000)
    random_state: int = 42


class DatasetResponse(BaseModel):
    id: int
    dataset_id: str
    version: str
    sha256: str
    row_count: int
    created_at: datetime


class JobCreateRequest(BaseModel):
    dataset_record_id: int
    model_type: Literal["baseline", "gbdt"] = "gbdt"
    random_state: int = 42
    model_name: str = "telco-churn"


class JobResponse(BaseModel):
    id: int
    dataset_record_id: int
    model_type: str
    random_state: int
    status: str
    mlflow_run_id: str | None
    passed_gate: bool
    error_message: str | None
    created_at: datetime
    finished_at: datetime | None


class PromoteRequest(BaseModel):
    target_stage: Literal["staging", "production"]


class ModelVersionResponse(BaseModel):
    id: int
    name: str
    version_number: int
    stage: str
    mlflow_run_id: str
    dataset_version: str
    git_commit: str
    metrics: dict[str, Any]
    passed_gate: bool
    created_at: datetime


class PredictRecord(BaseModel):
    customerID: str = "PRED-0001"
    gender: str = "Female"
    SeniorCitizen: int = 0
    Partner: str = "No"
    Dependents: str = "No"
    tenure: int = Field(ge=0, le=120)
    PhoneService: str = "Yes"
    MultipleLines: str = "No"
    InternetService: str = "Fiber optic"
    Contract: str = "Month-to-month"
    PaperlessBilling: str = "Yes"
    PaymentMethod: str = "Electronic check"
    MonthlyCharges: float = Field(ge=0.0, le=500.0)
    TotalCharges: float = Field(ge=0.0, le=50000.0)


class PredictResponse(BaseModel):
    model_id: int
    model_version: int
    stage: str
    predicted_churn: int
    churn_probability: float


class DriftCheckRequest(BaseModel):
    dataset_record_id: int
    records: list[PredictRecord] = Field(min_length=5)
