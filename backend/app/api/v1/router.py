"""API v1 router aggregation."""

from __future__ import annotations

from fastapi import APIRouter

from backend.app.api.v1 import auth, bot, datasets, health, jobs, models, monitoring

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(datasets.router)
api_router.include_router(jobs.router)
api_router.include_router(models.router)
api_router.include_router(monitoring.router)
api_router.include_router(bot.router)
