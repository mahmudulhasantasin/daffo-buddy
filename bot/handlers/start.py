"""/start and /connect handlers."""
import html

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database import repository as repo
from config import PUBLIC_BASE_URL

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.bot.send_chat_action(message.chat.id, "typing")
    _, kb = repo.get_or_create_user_and_kb(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    first_name = message.from_user.first_name or "bestie"
    await message.answer(
        f"✨ <b>Hey pookie!</b> ({html.escape(str(first_name))}) 💕\n"
        f"Welcome to <b>Daffo Buddy</b> — your personal AI study bestie!\n\n"
        f"🎓 Your Knowledge ID: <code>{html.escape(str(kb['knowledge_id']))}</code>\n\n"
        f"📁 <b>Upload files:</b> Send any PDF, PPTX, DOCX, or photo right here — or use /batch to upload/forward multiple files at once!\n\n"
        f"<b>Commands:</b>\n"
        f"  /shot — Quick temporary screenshot (gets a SHOT-XXXX ID for ChatGPT)\n"
        f"  /shots — List active screenshots with IDs\n"
        f"  /batch — Bulk/multiple file upload for a course\n"
        f"  /connect — Connect ChatGPT or Gemini\n"
        f"  /courses — View your courses\n"
        f"  /files — Browse your uploaded files\n"
        f"  /delete — Remove a file or course\n"
        f"  /share — Share your knowledge base\n"
        f"  /visibility — Set Public / Shared / Private\n"
        f"  /devices — Manage AI connections\n"
        f"  /help — Help & FAQ",
        parse_mode="HTML"
    )


@router.message(Command("connect"))
async def cmd_connect(message: Message):
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    mcp_url = f"{PUBLIC_BASE_URL}/mcp"
    await message.answer(
        f"🔗 <b>Connect your AI assistant to Daffo Buddy</b>\n\n"
        f"<b>Step 1:</b> Copy this MCP Server URL:\n"
        f"<code>{mcp_url}</code>\n\n"
        f"<b>Step 2 — ChatGPT:</b>\n"
        f"Settings → Connectors → Add Custom MCP → Paste URL → Select <i>OAuth</i> → Connect\n\n"
        f"<b>Step 2 — Gemini:</b>\n"
        f"Settings → Connected Apps → Add Custom App → Paste URL → Connect\n\n"
        f"<b>Step 3:</b> A confirmation message will appear here in Telegram. Just tap <b>✅ Allow Access</b>!\n\n"
        f"<i>Your Knowledge ID: <code>{kb['knowledge_id']}</code></i>",
        parse_mode="HTML"
    )


@router.message(Command("courses"))
async def cmd_courses(message: Message):
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    if not kb:
        await message.answer("Please start the bot first with /start")
        return
    courses = repo.list_courses(kb["id"])
    if not courses:
        await message.answer("📭 You have no courses yet. Upload a file to create your first course!")
        return
    lines = [f"📚 <b>Your Courses ({html.escape(str(kb['knowledge_id']))}):</b>\n"]
    for c in courses:
        lines.append(f"  • <b>{html.escape(str(c['course_code']))}</b> — {html.escape(str(c['course_name']))}")
    await message.answer("\n".join(lines), parse_mode="HTML")


@router.message(Command("files"))
async def cmd_files(message: Message):
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    if not kb:
        await message.answer("Please start the bot first with /start")
        return
    files = repo.list_files(kb["id"])
    if not files:
        await message.answer("📭 No files uploaded yet. Send a PDF/PPTX/DOCX or use /batch!")
        return

    lines = [f"🗂️ <b>Your Files ({len(files)} total — {html.escape(str(kb['knowledge_id']))}):</b>\n"]
    for f in files[:25]:
        c_code = f.get("courses", {}).get("course_code", "Course")
        size_mb = (f.get("file_size_bytes") or 0) / (1024 * 1024)
        lines.append(
            f"• <b>[{html.escape(str(c_code))}]</b> <code>{html.escape(str(f['file_name']))}</code>\n"
            f"  <i>{html.escape(str(f['exam_type']))} • {html.escape(str(f['file_category']))} • {size_mb:.2f} MB</i>"
        )
    if len(files) > 25:
        lines.append(f"\n<i>...and {len(files) - 25} more files. Ask your AI assistant to search all files!</i>")
    await message.answer("\n".join(lines), parse_mode="HTML")


@router.message(Command("devices"))
async def cmd_devices(message: Message):
    user = repo.get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    tokens = repo.list_active_tokens_for_user(user["id"])
    if not tokens:
        await message.answer(
            "📱 <b>Connected AI Clients</b>\n\n"
            "No active AI sessions found. Use /connect to link ChatGPT or Gemini!",
            parse_mode="HTML"
        )
        return
    lines = [f"📱 <b>Connected AI Clients ({len(tokens)} active):</b>\n"]
    for t in tokens[:10]:
        issued = str(t.get("issued_at", ""))[:10]
        lines.append(f"  • <b>{html.escape(str(t['client_id']))}</b> (connected {html.escape(issued)})")
    lines.append("\nTo disconnect all AI clients, send /logout")
    await message.answer("\n".join(lines), parse_mode="HTML")


@router.message(Command("logout"))
async def cmd_logout(message: Message):
    user = repo.get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    repo.revoke_all_tokens_for_user(user["id"])
    await message.answer("✅ All AI client connections have been revoked. Use /connect to reconnect.")


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "🤖 <b>Daffo Buddy Help</b>\n\n"
        "<b>Ways to upload:</b>\n"
        "• <b>Single File / Photo:</b> Send any PDF, PPTX, DOCX, or whiteboard photo (max 10 MB)\n"
        "• <b>Batch Upload:</b> Use /batch to upload or FORWARD multiple files for the same course all at once!\n\n"
        "<b>Manage files:</b>\n"
        "• Use /files to list files and /delete to remove any unwanted file or course.\n\n"
        "<b>Quick screenshot:</b>\n"
        "• /shot দিয়ে photo বা PNG/JPG file পাঠাও — SHOT-XXXX ID পাবা, 1h/6h/24h/permanent বাছতে পারবা। ChatGPT (MCP) কে ID টা বললেই exact screenshot টা দেখবে। /shots = active গুলোর list।\n\n"
        "<b>Forwarding files:</b>\n"
        "You can forward notes/slides directly from any Telegram channel, CR group, or chat into the bot.\n\n"
        "<b>File categories:</b>\n"
        "🖥️ Lecture Slide | 📓 Class Note | ❓ Previous Question\n"
        "📝 Assignment | 🔬 Lab Report | 📚 Book/Reference\n\n"
        "<b>Exam types:</b>\n"
        "📝 Midterm | 📋 Final | 📌 Both | ❓ Quiz | 📎 Other\n\n"
        "Need help? Contact @daffobuddybot",
        parse_mode="HTML"
    )


@router.message(Command("delete"))
async def cmd_delete(message: Message):
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    if not kb:
        await message.answer("Please start the bot first with /start")
        return

    files = repo.list_files(kb["id"])
    courses = repo.list_courses(kb["id"])
    if not files and not courses:
        await message.answer("📭 Nothing to delete — your Knowledge Base is empty.")
        return

    buttons = []
    for f in files[:12]:
        c_code = f.get("courses", {}).get("course_code", "")
        label = f"🗑️ [{c_code}] {f['file_name']}"[:58]
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"del_file:{f['id']}")])
    for c in courses[:8]:
        label = f"💥 Delete Course: {c['course_code']} ({c['course_name']})"[:58]
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"del_course:{c['id']}")])
    buttons.append([InlineKeyboardButton(text="❌ Close", callback_data="del_close")])

    await message.answer(
        "🗑️ <b>Delete a File or Course</b>\n\n"
        "Tap a file to remove it, or delete a course (which also removes its files):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("del_file:"))
async def on_delete_file(cb: CallbackQuery):
    file_id = cb.data.split(":", 1)[1]
    kb = repo.get_knowledge_base_by_telegram_id(cb.from_user.id)
    if not kb:
        await cb.answer("Please /start first.", show_alert=True)
        return
    deleted = repo.delete_file(file_id, kb["owner_id"])
    if deleted:
        await cb.message.edit_text("✅ File deleted from your Knowledge Base.")
        await cb.answer("Deleted!")
    else:
        await cb.answer("⚠️ File not found or already deleted.", show_alert=True)


@router.callback_query(F.data.startswith("del_course:"))
async def on_delete_course(cb: CallbackQuery):
    course_id = cb.data.split(":", 1)[1]
    kb = repo.get_knowledge_base_by_telegram_id(cb.from_user.id)
    if not kb:
        await cb.answer("Please /start first.", show_alert=True)
        return
    deleted = repo.delete_course(course_id, kb["owner_id"])
    if deleted:
        await cb.message.edit_text("✅ Course and its files deleted from your Knowledge Base.")
        await cb.answer("Course deleted!")
    else:
        await cb.answer("⚠️ Course not found or already deleted.", show_alert=True)


@router.callback_query(F.data == "del_close")
async def on_delete_close(cb: CallbackQuery):
    await cb.message.delete()
    await cb.answer()
