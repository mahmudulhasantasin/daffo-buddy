"""Telegram Bot entry point — supports both Webhook (production) and Polling (local)."""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncio
import hashlib
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, Update
from config import BOT_TOKEN, LOG_LEVEL, PUBLIC_BASE_URL, SIGNED_URL_SECRET
from bot.handlers import start, upload, connect, share

logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO))
logger = logging.getLogger("daffo.bot")

bot_instance: Bot | None = None
dp_instance: Dispatcher | None = None
_is_polling: bool = False


def get_webhook_secret() -> str:
    """Deterministic secret token (A-Za-z0-9_-) for Telegram webhook verification."""
    return hashlib.sha256(f"{BOT_TOKEN}:{SIGNED_URL_SECRET}".encode()).hexdigest()[:32]


async def init_bot() -> tuple[Bot, Dispatcher]:
    """Initialize Bot + Dispatcher, register routers and command menu."""
    global bot_instance, dp_instance
    if bot_instance is None:
        bot_instance = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    if dp_instance is None:
        dp_instance = Dispatcher(storage=MemoryStorage())
        dp_instance.include_router(start.router)
        dp_instance.include_router(share.router)
        dp_instance.include_router(upload.router)
        dp_instance.include_router(connect.router)

        try:
            await bot_instance.set_my_commands([
                BotCommand(command="start", description="Start bot & get your Knowledge ID"),
                BotCommand(command="shot", description="Quick temporary screenshot with an ID"),
                BotCommand(command="shots", description="List active screenshots + IDs"),
                BotCommand(command="batch", description="Upload/forward multiple files at once"),
                BotCommand(command="done", description="Finish batch upload"),
                BotCommand(command="cancel", description="Cancel active upload"),
                BotCommand(command="courses", description="View your courses"),
                BotCommand(command="files", description="Browse your uploaded files"),
                BotCommand(command="delete", description="Delete a file or course"),
                BotCommand(command="connect", description="Connect ChatGPT or Gemini"),
                BotCommand(command="share", description="Share your knowledge base"),
                BotCommand(command="unshare", description="Remove share access"),
                BotCommand(command="visibility", description="Set Private / Shared / Public"),
                BotCommand(command="devices", description="Manage connected AI clients"),
                BotCommand(command="logout", description="Disconnect all AI clients"),
                BotCommand(command="help", description="Help & FAQ"),
            ])
        except Exception as e:
            logger.warning(f"Could not set bot commands menu: {e}")

    return bot_instance, dp_instance


async def setup_bot_webhook() -> str:
    """Register Telegram Webhook URL for production (auto-wakes Render on messages)."""
    bot, _ = await init_bot()
    webhook_url = f"{PUBLIC_BASE_URL}/telegram/webhook"
    await bot.set_webhook(
        url=webhook_url,
        allowed_updates=["message", "callback_query"],
        secret_token=get_webhook_secret(),
        drop_pending_updates=False,
    )
    logger.info(f"Telegram Webhook registered: {webhook_url}")
    return webhook_url


async def process_telegram_update(payload: dict) -> None:
    """Process an incoming Telegram webhook update."""
    bot, dp = await init_bot()
    update = Update.model_validate(payload, context={"bot": bot})
    await dp.feed_update(bot, update)


async def start_bot_polling():
    """Start bot polling (for local development)."""
    global _is_polling
    bot, dp = await init_bot()
    await bot.delete_webhook(drop_pending_updates=False)
    _is_polling = True
    logger.info("Daffo Buddy Bot starting in polling mode...")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])


async def stop_bot_polling():
    """Gracefully stop polling (if active) and close bot HTTP session."""
    global bot_instance, dp_instance, _is_polling
    if _is_polling and dp_instance:
        await dp_instance.stop_polling()
        _is_polling = False
    if bot_instance:
        await bot_instance.session.close()


async def main():
    await start_bot_polling()


if __name__ == "__main__":
    asyncio.run(main())
