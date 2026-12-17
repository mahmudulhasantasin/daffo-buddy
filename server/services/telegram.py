"""Telegram service — cached file proxy fetch + OAuth approval notification."""
import logging
import time
from collections import OrderedDict
import httpx
from aiogram import Bot
from config import BOT_TOKEN
from bot.keyboards.menus import oauth_approve_keyboard
from database import repository as repo

logger = logging.getLogger("daffo.services.telegram")

_bot = Bot(token=BOT_TOKEN)

# In-memory LRU + TTL cache for downloaded Telegram file bytes
# Caps total RAM at 50 MB so Render free tier (512 MB) never OOMs.
_FILE_CACHE: OrderedDict[str, tuple[float, bytes]] = OrderedDict()
_FILE_CACHE_BYTES: int = 0
_CACHE_TTL_SECONDS: float = 300.0
_CACHE_MAX_BYTES: int = 50 * 1024 * 1024


def _cache_get(file_id: str) -> bytes | None:
    global _FILE_CACHE_BYTES
    entry = _FILE_CACHE.get(file_id)
    if entry is None:
        return None
    ts, data = entry
    if time.monotonic() - ts > _CACHE_TTL_SECONDS:
        _FILE_CACHE.pop(file_id, None)
        _FILE_CACHE_BYTES -= len(data)
        return None
    _FILE_CACHE.move_to_end(file_id)
    return data


def _cache_put(file_id: str, data: bytes) -> None:
    global _FILE_CACHE_BYTES
    if len(data) > _CACHE_MAX_BYTES // 2:
        return  # Don't let one huge blob evict everything
    if file_id in _FILE_CACHE:
        _, old = _FILE_CACHE.pop(file_id)
        _FILE_CACHE_BYTES -= len(old)
    while _FILE_CACHE and (_FILE_CACHE_BYTES + len(data) > _CACHE_MAX_BYTES):
        _, evicted = _FILE_CACHE.popitem(last=False)
        _FILE_CACHE_BYTES -= len(evicted)
    _FILE_CACHE[file_id] = (time.monotonic(), data)
    _FILE_CACHE_BYTES += len(data)


async def fetch_telegram_file_bytes(telegram_file_id: str) -> bytes:
    """Download a file from Telegram by file_id (with 5-min LRU RAM cache). Max 20 MB via public Bot API."""
    cached = _cache_get(telegram_file_id)
    if cached is not None:
        return cached

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(
            f"https://api.telegram.org/bot{BOT_TOKEN}/getFile",
            params={"file_id": telegram_file_id},
        )
        resp.raise_for_status()
        file_path = resp.json()["result"]["file_path"]
        dl = await client.get(f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}")
        dl.raise_for_status()
        _cache_put(telegram_file_id, dl.content)
        return dl.content


async def stream_telegram_file(telegram_file_id: str):
    """Async generator streaming file bytes from Telegram (serves from cache if warm)."""
    cached = _cache_get(telegram_file_id)
    if cached is not None:
        chunk_size = 65536
        for i in range(0, len(cached), chunk_size):
            yield cached[i : i + chunk_size]
        return

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(
            f"https://api.telegram.org/bot{BOT_TOKEN}/getFile",
            params={"file_id": telegram_file_id},
        )
        resp.raise_for_status()
        file_path = resp.json()["result"]["file_path"]
        async with client.stream("GET", f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}") as stream:
            async for chunk in stream.aiter_bytes(chunk_size=65536):
                yield chunk


async def send_oauth_approval_to_user(user_id_in_db: str, session_id: str, client_id: str) -> int:
    """Send the Telegram Approve/Deny message to the user and return message_id."""
    telegram_id = repo.get_user_telegram_id(user_id_in_db)
    if telegram_id is None:
        raise ValueError(f"User {user_id_in_db} not found.")
    client_name = client_id.replace("_", " ").title()
    msg = await _bot.send_message(
        chat_id=telegram_id,
        text=(
            f"🔐 <b>AI Connection Request</b>\n\n"
            f"<b>{client_name}</b> wants to access your Daffo Buddy files.\n\n"
            f"Tap <b>✅ Allow Access</b> to connect, or <b>❌ Deny</b> to reject."
        ),
        reply_markup=oauth_approve_keyboard(session_id),
        parse_mode="HTML",
    )
    return msg.message_id
