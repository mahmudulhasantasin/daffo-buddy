"""OAuth Approve / Deny button handler (Telegram side)."""
import logging
from aiogram import Router, F
from aiogram.types import CallbackQuery
from database import repository as repo

logger = logging.getLogger("daffo.bot.oauth")
router = Router()


@router.callback_query(F.data.startswith("oauth_approve:"))
async def on_oauth_approve(cb: CallbackQuery):
    session_id = cb.data.split(":", 1)[1]
    session = repo.get_oauth_session_by_id(session_id)
    if not session or session["status"] != "pending":
        await cb.answer("⚠️ This request has already been handled or expired.", show_alert=True)
        return

    kb = repo.get_knowledge_base_by_telegram_id(cb.from_user.id)
    repo.approve_oauth_session(
        state=session["state"],
        user_id=kb["owner_id"],
        knowledge_id=kb["knowledge_id"],
        telegram_msg_id=cb.message.message_id,
    )
    await cb.message.edit_text(
        f"✅ <b>Access Granted!</b>\n\n"
        f"<b>{session['client_id'].upper()}</b> can now access your Daffo Buddy files.\n"
        f"Return to your AI assistant — it should be connected now!\n\n"
        f"<i>To revoke access anytime, use /logout</i>",
        parse_mode="HTML"
    )
    await cb.answer("✅ Access granted!")


@router.callback_query(F.data.startswith("oauth_deny:"))
async def on_oauth_deny(cb: CallbackQuery):
    session_id = cb.data.split(":", 1)[1]
    session = repo.get_oauth_session_by_id(session_id)
    if not session or session["status"] != "pending":
        await cb.answer("⚠️ This request has already been handled or expired.", show_alert=True)
        return
    repo.deny_oauth_session(session["state"])
    await cb.message.edit_text("❌ <b>Access Denied.</b>\nThe AI client connection was rejected.", parse_mode="HTML")
    await cb.answer("❌ Access denied.")
