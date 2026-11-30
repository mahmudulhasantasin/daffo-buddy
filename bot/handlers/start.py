"""/start and /connect handlers."""
from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from database import repository as repo
from config import PUBLIC_BASE_URL

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    user = repo.get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    await message.answer(
        f"👋 Welcome to <b>Daffo Buddy</b>!\n\n"
        f"🎓 Your Knowledge ID: <code>{kb['knowledge_id']}</code>\n\n"
        f"📁 <b>Upload files:</b> Send a single file or use /batch to upload/forward multiple files at once!\n\n"
        f"<b>Commands:</b>\n"
        f"  /batch — Bulk/multiple file upload for a course\n"
        f"  /connect — Connect ChatGPT or Gemini\n"
        f"  /courses — View your courses\n"
        f"  /files — Browse your files\n"
        f"  /share — Share your knowledge base\n"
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
    courses = repo.list_courses(kb["id"])
    if not courses:
        await message.answer("📭 You have no courses yet. Upload a file to create your first course!")
        return
    lines = [f"📚 <b>Your Courses ({kb['knowledge_id']}):</b>\n"]
    for c in courses:
        lines.append(f"  • <b>{c['course_code']}</b> — {c['course_name']}")
    await message.answer("\n".join(lines), parse_mode="HTML")


@router.message(Command("devices"))
async def cmd_devices(message: Message):
    await message.answer(
        "📱 <b>Connected AI Clients</b>\n\n"
        "To disconnect all AI clients from your account, send /logout\n\n"
        "<i>(Detailed per-device management coming soon)</i>",
        parse_mode="HTML"
    )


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
        "• <b>Single File:</b> Send any PDF, PPTX, or DOCX (max 10 MB)\n"
        "• <b>Batch Upload:</b> Use /batch to upload or FORWARD multiple files for the same course all at once!\n\n"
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
