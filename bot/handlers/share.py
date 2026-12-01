"""/share, /unshare, and /visibility handlers."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database import repository as repo

router = Router()

VISIBILITY_LABELS = {
    "private": "🔒 Private (only you)",
    "shared": "👥 Shared (you + selected friends)",
    "public": "🌍 Public (anyone with your Knowledge ID)",
}


def _visibility_keyboard(current: str) -> InlineKeyboardMarkup:
    buttons = []
    for mode, label in VISIBILITY_LABELS.items():
        prefix = "✅ " if mode == current else ""
        buttons.append([InlineKeyboardButton(text=f"{prefix}{label}", callback_data=f"vis:{mode}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def _resolve_target_user(arg: str) -> dict | None:
    arg = arg.strip()
    if arg.lstrip("-").isdigit():
        return repo.get_user_by_telegram_id(int(arg))
    return repo.get_user_by_username(arg)


@router.message(Command("visibility"))
async def cmd_visibility(message: Message):
    repo.get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) > 1:
        mode = parts[1].strip().lower()
        if mode in VISIBILITY_LABELS:
            repo.update_knowledge_base_visibility(kb["id"], mode)
            await message.answer(
                f"✅ Visibility updated to <b>{VISIBILITY_LABELS[mode]}</b>\n"
                f"🎓 Knowledge ID: <code>{kb['knowledge_id']}</code>",
                parse_mode="HTML",
            )
            return

    await message.answer(
        f"🔐 <b>Knowledge Base Visibility</b>\n\n"
        f"🎓 Knowledge ID: <code>{kb['knowledge_id']}</code>\n"
        f"Current: <b>{VISIBILITY_LABELS.get(kb['visibility'], kb['visibility'])}</b>\n\n"
        f"Choose who can access your files:",
        reply_markup=_visibility_keyboard(kb["visibility"]),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("vis:"))
async def on_visibility_selected(cb: CallbackQuery):
    mode = cb.data.split(":", 1)[1]
    if mode not in VISIBILITY_LABELS:
        await cb.answer("Invalid option", show_alert=True)
        return
    kb = repo.get_knowledge_base_by_telegram_id(cb.from_user.id)
    if not kb:
        await cb.answer("Please /start first.", show_alert=True)
        return
    repo.update_knowledge_base_visibility(kb["id"], mode)
    await cb.message.edit_text(
        f"✅ <b>Visibility updated!</b>\n\n"
        f"🎓 Knowledge ID: <code>{kb['knowledge_id']}</code>\n"
        f"Current: <b>{VISIBILITY_LABELS[mode]}</b>",
        reply_markup=_visibility_keyboard(mode),
        parse_mode="HTML",
    )
    await cb.answer(f"Set to {mode}")


@router.message(Command("share"))
async def cmd_share(message: Message):
    repo.get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(
            f"🤝 <b>Share Your Knowledge Base</b>\n\n"
            f"🎓 Your Knowledge ID: <code>{kb['knowledge_id']}</code>\n"
            f"🔐 Current Visibility: <b>{VISIBILITY_LABELS.get(kb['visibility'], kb['visibility'])}</b>\n\n"
            f"<b>Ways to share:</b>\n"
            f"1️⃣ Share with a specific friend:\n"
            f"<code>/share @username</code> or <code>/share telegram_id</code>\n\n"
            f"2️⃣ Or make it open to anyone with your Knowledge ID using /visibility",
            parse_mode="HTML",
        )
        return

    target = _resolve_target_user(parts[1])
    if not target:
        await message.answer(
            "⚠️ User not found! Ask your friend to start @daffobuddybot with /start first, then try again."
        )
        return
    if target["id"] == kb["owner_id"]:
        await message.answer("😄 You already own this Knowledge Base!")
        return

    repo.add_share_permission(kb["id"], target["id"])
    if kb["visibility"] == "private":
        repo.update_knowledge_base_visibility(kb["id"], "shared")

    name = target.get("full_name") or target.get("username") or str(target["telegram_id"])
    await message.answer(
        f"✅ Shared with <b>{name}</b>!\n"
        f"They can now access your files using Knowledge ID: <code>{kb['knowledge_id']}</code>",
        parse_mode="HTML",
    )


@router.message(Command("unshare"))
async def cmd_unshare(message: Message):
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    if not kb:
        await message.answer("Please start the bot first with /start")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Usage: <code>/unshare @username</code> or <code>/unshare telegram_id</code>", parse_mode="HTML")
        return

    target = _resolve_target_user(parts[1])
    if not target:
        await message.answer("⚠️ User not found.")
        return

    repo.remove_share_permission(kb["id"], target["id"])
    name = target.get("full_name") or target.get("username") or str(target["telegram_id"])
    await message.answer(f"🚫 Removed access for <b>{name}</b>.", parse_mode="HTML")
