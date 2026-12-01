"""Application configuration via environment variables."""

from __future__ import annotations

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment or .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite:///./mlops_factory.db"
    mlflow_tracking_uri: str = "sqlite:///./mlflow.db"
    jwt_secret_key: str = "dev-insecure-secret-key-change-me-32-chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    data_raw_dir: str = "data/raw"
    data_manifests_dir: str = "data/manifests"
    rate_limit_per_minute: int = 120


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
