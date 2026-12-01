"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.v1.router import api_router
from backend.app.core.config import Settings, get_settings
from backend.app.core.database import build_engine, build_session_factory, init_db
from backend.app.core.rate_limit import RateLimitMiddleware


def create_app(settings_override: Settings | None = None) -> FastAPI:
    """Create and configure the MLOps Factory FastAPI application."""
    settings = settings_override or get_settings()
    engine = build_engine(settings.database_url)
    session_factory = build_session_factory(engine)
    init_db(engine)

    app = FastAPI(
        title="MLOps Factory API",
        version="0.2.0",
        description="Model lifecycle management, registry, inference, and drift monitoring API.",
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory

    app.add_middleware(
        RateLimitMiddleware,
        max_requests_per_minute=settings.rate_limit_per_minute,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)
    return app


app = create_app()
