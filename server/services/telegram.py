"""Telegram service — file proxy fetch + OAuth approval notification."""
import logging
import httpx
from aiogram import Bot
from config import BOT_TOKEN, STORAGE_CHANNEL_ID
from bot.keyboards.menus import oauth_approve_keyboard

logger = logging.getLogger("daffo.services.telegram")

_bot = Bot(token=BOT_TOKEN)


async def fetch_telegram_file_bytes(telegram_file_id: str) -> bytes:
    """Download a file from Telegram by file_id. Max 20 MB via public Bot API."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: Get file path
        resp = await client.get(
            f"https://api.telegram.org/bot{BOT_TOKEN}/getFile",
            params={"file_id": telegram_file_id}
        )
        resp.raise_for_status()
        file_path = resp.json()["result"]["file_path"]
        # Step 2: Download file bytes
        dl = await client.get(f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}")
        dl.raise_for_status()
        return dl.content


async def stream_telegram_file(telegram_file_id: str):
    """Async generator streaming file bytes from Telegram (for proxy endpoint)."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(
            f"https://api.telegram.org/bot{BOT_TOKEN}/getFile",
            params={"file_id": telegram_file_id}
        )
        resp.raise_for_status()
        file_path = resp.json()["result"]["file_path"]
        async with client.stream("GET", f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}") as stream:
            async for chunk in stream.aiter_bytes(chunk_size=65536):
                yield chunk


async def send_oauth_approval_to_user(user_id_in_db: str, state: str, client_id: str) -> int:
    """Send the Telegram Approve/Deny message to the user and return message_id."""
    from supabase import create_client
    from config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
    db = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    user_row = db.table("users").select("telegram_id").eq("id", user_id_in_db).execute()
    if not user_row.data:
        raise ValueError(f"User {user_id_in_db} not found.")
    telegram_id = user_row.data[0]["telegram_id"]
    client_name = client_id.replace("_", " ").title()
    msg = await _bot.send_message(
        chat_id=telegram_id,
        text=(
            f"🔐 <b>AI Connection Request</b>\n\n"
            f"<b>{client_name}</b> wants to access your Daffo Buddy files.\n\n"
            f"Tap <b>✅ Allow Access</b> to connect, or <b>❌ Deny</b> to reject."
        ),
        reply_markup=oauth_approve_keyboard(state),
        parse_mode="HTML"
    )
    return msg.message_id
