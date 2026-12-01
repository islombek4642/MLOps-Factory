from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'test_app.db').as_posix()}",
        mlflow_tracking_uri=f"sqlite:///{(tmp_path / 'test_mlflow.db').as_posix()}",
        jwt_secret_key="test-secret-key-at-least-32-characters-long",
        data_raw_dir=str(tmp_path / "raw"),
        data_manifests_dir=str(tmp_path / "manifests"),
    )


@pytest.fixture()
def client(test_settings: Settings):
    app = create_app(settings_override=test_settings)
    with TestClient(app) as c:
        yield c


def register_and_login(
    client: TestClient,
    username: str,
    password: str = "Password123!",
    role: str = "viewer",
) -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": password,
            "role": role,
        },
    )
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
