"""Telegram Bot entry point."""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN, LOG_LEVEL
from bot.handlers import start, upload, connect

logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO))
logger = logging.getLogger("daffo.bot")

bot_instance: Bot | None = None
dp_instance: Dispatcher | None = None


async def start_bot_polling():
    """Start bot polling (can be called from FastAPI lifespan or standalone)."""
    global bot_instance, dp_instance
    bot_instance = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp_instance = Dispatcher(storage=MemoryStorage())

    dp_instance.include_router(start.router)
    dp_instance.include_router(upload.router)
    dp_instance.include_router(connect.router)

    logger.info("Daffo Buddy Bot starting...")
    await dp_instance.start_polling(bot_instance, allowed_updates=["message", "callback_query"])


async def stop_bot_polling():
    """Gracefully stop polling."""
    global bot_instance, dp_instance
    if dp_instance:
        await dp_instance.stop_polling()
    if bot_instance:
        await bot_instance.session.close()


async def main():
    await start_bot_polling()


if __name__ == "__main__":
    asyncio.run(main())
