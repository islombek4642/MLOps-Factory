"""Aiogram 3 bot entry point."""

from __future__ import annotations

import asyncio

from aiogram import Bot, Dispatcher

from bot.client import BackendBotClient
from bot.config import load_bot_config
from bot.handlers.commands import router


async def run_bot() -> None:
    """Start Aiogram 3 polling loop."""
    cfg = load_bot_config()
    if not cfg.token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN environment variable is required.")

    bot = Bot(token=cfg.token)
    dp = Dispatcher()
    dp["api"] = BackendBotClient(base_url=cfg.backend_url)
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(run_bot())
