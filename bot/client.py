"""Async HTTP client communicating with MLOps Factory backend."""

from __future__ import annotations

import httpx


class BackendBotError(RuntimeError):
    """Raised when the backend returns an error response."""

    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class BackendBotClient:
    """Wrapper around /api/v1/bot endpoints."""

    def __init__(self, base_url: str, client: httpx.AsyncClient | None = None):
        self.base_url = base_url.rstrip("/")
        self._client = client

    async def _request(self, method: str, path: str, **kwargs):
        if self._client is not None:
            resp = await self._client.request(method, f"{self.base_url}{path}", **kwargs)
        else:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.request(method, f"{self.base_url}{path}", **kwargs)
        if resp.status_code >= 400:
            detail = resp.json().get("detail", resp.text) if resp.content else resp.reason_phrase
            raise BackendBotError(resp.status_code, str(detail))
        return resp.json()

    async def verify_link(self, code: str, chat_id: str, username: str | None) -> dict:
        return await self._request(
            "POST",
            "/api/v1/bot/verify-link",
            json={"code": code, "telegram_chat_id": chat_id, "telegram_username": username},
        )

    async def list_datasets(self, chat_id: str) -> list[dict]:
        return await self._request("GET", f"/api/v1/bot/by-chat/{chat_id}/datasets")

    async def run_job(self, chat_id: str, dataset_record_id: int, model_type: str = "gbdt") -> dict:
        return await self._request(
            "POST",
            f"/api/v1/bot/by-chat/{chat_id}/run",
            json={"dataset_record_id": dataset_record_id, "model_type": model_type},
        )

    async def get_status(self, chat_id: str, job_id: int) -> dict:
        return await self._request("GET", f"/api/v1/bot/by-chat/{chat_id}/status/{job_id}")

    async def get_alerts(self, chat_id: str) -> list[dict]:
        return await self._request("GET", f"/api/v1/bot/by-chat/{chat_id}/alerts")

    async def get_history(self, chat_id: str) -> list[dict]:
        return await self._request("GET", f"/api/v1/bot/by-chat/{chat_id}/history")

    async def get_report(self, chat_id: str) -> dict:
        return await self._request("GET", f"/api/v1/bot/by-chat/{chat_id}/report")

    async def upload_dataset(
        self,
        chat_id: str,
        filename: str,
        content: bytes,
        dataset_id: str = "telco_churn",
        version: str = "1.0.0",
    ) -> dict:
        return await self._request(
            "POST",
            f"/api/v1/bot/by-chat/{chat_id}/upload",
            files={"file": (filename, content, "text/csv")},
            data={"dataset_id": dataset_id, "version": version},
        )
