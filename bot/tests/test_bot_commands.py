from pathlib import Path
import httpx
import pytest

from backend.app.core.config import Settings
from backend.app.main import create_app
from bot.client import BackendBotClient
from bot.handlers.commands import build_help_text, format_datasets_text, format_report_text
from bot.services.notifications import (
    format_deploy_alert,
    format_drift_alert,
    format_training_alert,
)


def test_notification_formatters():
    assert "muvaffaqiyatli" in format_training_alert(1, "gbdt", True)
    assert "v3" in format_deploy_alert("telco-churn", 3, "production")
    assert "CRITICAL" in format_drift_alert("critical", 0.42)


def test_help_and_formatting_helpers():
    help_text = build_help_text()
    for cmd in ["/start", "/link", "/datasets", "/run", "/status", "/alerts", "/report", "/history"]:
        assert cmd in help_text

    assert "Datasetlar" in format_datasets_text(
        [{"id": 1, "dataset_id": "telco_churn", "version": "1.0.0", "row_count": 300}]
    )
    assert "v2" in format_report_text(
        {"datasets_count": 1, "jobs_count": 2, "models_count": 2, "production_version": 2}
    )


@pytest.mark.asyncio
async def test_bot_client_against_asgi_backend(tmp_path: Path):
    settings = Settings(
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'bot_test.db').as_posix()}",
        mlflow_tracking_uri=f"sqlite:///{(tmp_path / 'bot_mlflow.db').as_posix()}",
        jwt_secret_key="test-secret-key-at-least-32-characters-long",
        data_raw_dir=str(tmp_path / "raw"),
        data_manifests_dir=str(tmp_path / "manifests"),
    )
    app = create_app(settings_override=settings)
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http_client:
        await http_client.post(
            "/api/v1/auth/register",
            json={"username": "tg_eng", "email": "tg@example.com", "password": "Password123!", "role": "ml_engineer"},
        )
        tok = (
            await http_client.post(
                "/api/v1/auth/login",
                json={"username": "tg_eng", "password": "Password123!"},
            )
        ).json()["access_token"]
        code = (
            await http_client.post(
                "/api/v1/bot/link-code",
                headers={"Authorization": f"Bearer {tok}"},
            )
        ).json()["code"]

        bot_client = BackendBotClient(base_url="http://test", client=http_client)
        linked = await bot_client.verify_link(code=code, chat_id="555111", username="tg_eng")
        assert linked["username"] == "tg_eng"

        datasets = await bot_client.list_datasets("555111")
        assert datasets == []

        from ml.data.generator import generate_telco_churn

        csv_bytes = generate_telco_churn(n_samples=60, random_state=42).to_csv(index=False).encode("utf-8")
        uploaded = await bot_client.upload_dataset("555111", "sample.csv", csv_bytes)
        assert uploaded["row_count"] == 60
