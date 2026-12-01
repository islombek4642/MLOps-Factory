"""Telegram bot settings loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class BotConfig:
    """Runtime configuration for Aiogram 3 bot."""

    token: str
    backend_url: str


def load_bot_config() -> BotConfig:
    """Read bot token and backend URL from environment."""
    return BotConfig(
        token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        backend_url=os.getenv("BACKEND_URL", "http://127.0.0.1:8000"),
    )
