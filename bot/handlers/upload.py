"""File upload handler — Single file wizard & Bulk/Batch upload wizard (supporting forwarded files)."""
import logging
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, Document
from aiogram.fsm.context import FSMContext
from bot.states import UploadWizard, BatchUploadWizard
from bot.keyboards.menus import (
    course_keyboard, exam_type_keyboard,
    file_category_keyboard, skip_topic_keyboard, confirm_keyboard,
    batch_collecting_keyboard
)
from database import repository as repo
from config import STORAGE_CHANNEL_ID, MAX_FILE_SIZE_BYTES

logger = logging.getLogger("daffo.bot.upload")
router = Router()

SUPPORTED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",  # pptx
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",    # docx
    "application/msword",
    "application/vnd.ms-powerpoint",
}

EXAM_LABEL = {
    "midterm": "📝 Midterm", "final": "📋 Final", "both": "📌 Both",
    "quiz": "❓ Quiz", "other": "📎 Other",
}
CAT_LABEL = {
    "lecture_slide": "🖥️ Lecture Slide", "class_note": "📓 Class Note",
    "previous_question": "❓ Previous Question", "assignment": "📝 Assignment",
    "lab_report": "🔬 Lab Report", "book_reference": "📚 Book/Reference", "other": "📎 Other",
}


# ====================================================================
# CANCEL ANY ACTIVE UPLOAD WIZARD (/cancel)
# ====================================================================

@router.message(Command("cancel"))
async def cmd_cancel_upload(message: Message, state: FSMContext):
    current = await state.get_state()
    if current is None:
        await message.reply("ℹ️ Nothing active to cancel.")
        return
    data = await state.get_data()
    count = data.get("batch_count", 0)
    await state.clear()
    if count:
        await message.reply(f"🛑 Upload cancelled. ({count} files already saved remain in your database.)")
    else:
        await message.reply("🛑 Upload cancelled.")


# ====================================================================
# BATCH UPLOAD WIZARD (/batch)
# ====================================================================

@router.message(Command("batch"))
async def cmd_batch_upload(message: Message, state: FSMContext):
    """Start batch upload setup: Course -> Exam -> Category -> Drop all files."""
    await state.clear()
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    if not kb:
        await message.reply("Please start the bot first with /start")
        return

    courses = repo.list_courses(kb["id"])
    await state.update_data(kb_id=kb["id"], owner_id=kb["owner_id"])
    await message.reply(
        "📦 <b>Batch Upload Mode</b>\n\n"
        "Upload multiple files (or forward them from other channels/chats) to the <b>same course</b> all at once!\n\n"
        "Which course do these files belong to?",
        reply_markup=course_keyboard(courses),
        parse_mode="HTML"
    )
    await state.set_state(BatchUploadWizard.waiting_for_course_selection)


@router.callback_query(BatchUploadWizard.waiting_for_course_selection, F.data.startswith("course:"))
async def on_batch_course_selected(cb: CallbackQuery, state: FSMContext):
    course_id = cb.data.split(":", 1)[1]
    if course_id == "new":
        await cb.message.edit_text("✍️ Enter the <b>Course Code</b> (e.g. <code>CSE215</code>):", parse_mode="HTML")
        await state.set_state(BatchUploadWizard.waiting_for_new_course_code)
    else:
        await state.update_data(course_id=course_id)
        await cb.message.edit_text("Which exam are these batch files related to?", reply_markup=exam_type_keyboard())
        await state.set_state(BatchUploadWizard.waiting_for_exam_type)
    await cb.answer()


@router.message(BatchUploadWizard.waiting_for_new_course_code)
async def on_batch_new_course_code(message: Message, state: FSMContext):
    code = message.text.strip().upper()
    await state.update_data(new_course_code=code)
    await message.reply(f"✍️ Now enter the <b>Course Name</b> for <code>{code}</code> (e.g. <code>Data Structures</code>):", parse_mode="HTML")
    await state.set_state(BatchUploadWizard.waiting_for_new_course_name)


@router.message(BatchUploadWizard.waiting_for_new_course_name)
async def on_batch_new_course_name(message: Message, state: FSMContext):
    data = await state.get_data()
    course = repo.get_or_create_course(
        kb_id=data["kb_id"], owner_id=data["owner_id"],
        course_code=data["new_course_code"], course_name=message.text.strip(), semester=None
    )
    await state.update_data(course_id=course["id"], course_display=f"{course['course_code']} — {course['course_name']}")
    await message.reply("Which exam are these batch files related to?", reply_markup=exam_type_keyboard())
    await state.set_state(BatchUploadWizard.waiting_for_exam_type)


@router.callback_query(BatchUploadWizard.waiting_for_exam_type, F.data.startswith("exam:"))
async def on_batch_exam_type(cb: CallbackQuery, state: FSMContext):
    exam_type = cb.data.split(":", 1)[1]
    await state.update_data(exam_type=exam_type)
    await cb.message.edit_text("What is the default category for these files?", reply_markup=file_category_keyboard())
    await state.set_state(BatchUploadWizard.waiting_for_file_category)
    await cb.answer()


@router.callback_query(BatchUploadWizard.waiting_for_file_category, F.data.startswith("cat:"))
async def on_batch_category(cb: CallbackQuery, state: FSMContext):
    category = cb.data.split(":", 1)[1]
    await state.update_data(file_category=category, batch_count=0, batch_files=[])
    data = await state.get_data()

    # Get course details for display
    kb_id = data["kb_id"]
    courses = repo.list_courses(kb_id)
    c_info = next((c for c in courses if c["id"] == data["course_id"]), None)
    course_label = f"{c_info['course_code']} ({c_info['course_name']})" if c_info else "Selected Course"

    await cb.message.edit_text(
        f"🚀 <b>Batch Upload Mode is now ACTIVE!</b>\n\n"
        f"📚 <b>Course:</b> {course_label}\n"
        f"📝 <b>Exam:</b> {EXAM_LABEL.get(data['exam_type'], data['exam_type'])}\n"
        f"🗂️ <b>Category:</b> {CAT_LABEL.get(category, category)}\n\n"
        f"📥 <b>Now send or FORWARD as many files as you want!</b>\n"
        f"• Direct PDF / PPTX / DOCX uploads (≤ 10 MB)\n"
        f"• Forwarded files from channels, CR groups, or chats\n\n"
        f"When finished, tap <b>✅ Done Uploading</b> or send <code>/done</code>.",
        reply_markup=batch_collecting_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(BatchUploadWizard.collecting_files)
    await cb.answer()


# ---- Handle incoming files in batch mode (direct or forwarded) ----
@router.message(BatchUploadWizard.collecting_files, F.document)
async def on_batch_file_received(message: Message, state: FSMContext, bot: Bot):
    doc: Document = message.document
    data = await state.get_data()

    # Size check
    if doc.file_size and doc.file_size > MAX_FILE_SIZE_BYTES:
        mb = MAX_FILE_SIZE_BYTES // (1024 * 1024)
        await message.reply(f"⚠️ Skipped <code>{doc.file_name}</code>: Exceeds <b>{mb} MB</b> limit.", parse_mode="HTML")
        return

    # MIME check
    if doc.mime_type not in SUPPORTED_MIME_TYPES:
        await message.reply(f"⚠️ Skipped <code>{doc.file_name}</code>: Unsupported format (must be PDF, PPTX, or DOCX).", parse_mode="HTML")
        return

    # Forward to central private storage channel
    forwarded = await bot.forward_message(
        chat_id=STORAGE_CHANNEL_ID,
        from_chat_id=message.chat.id,
        message_id=message.message_id
    )

    # Save to database immediately
    repo.save_file_metadata({
        "owner_id": data["owner_id"],
        "knowledge_base_id": data["kb_id"],
        "course_id": data["course_id"],
        "telegram_file_id": doc.file_id,
        "telegram_chat_id": STORAGE_CHANNEL_ID,
        "telegram_message_id": forwarded.message_id,
        "file_name": doc.file_name or "document",
        "mime_type": doc.mime_type,
        "file_size_bytes": doc.file_size or 0,
        "exam_type": data["exam_type"],
        "file_category": data["file_category"],
        "topic": None,
    })

    batch_count = data.get("batch_count", 0) + 1
    batch_files = data.get("batch_files", [])
    batch_files.append(doc.file_name or "document")
    await state.update_data(batch_count=batch_count, batch_files=batch_files)

    is_fwd = " [Forwarded]" if (message.forward_origin or message.forward_from or message.forward_from_chat) else ""
    await message.reply(
        f"✅ <b>({batch_count}) Saved:</b> <code>{doc.file_name}</code>{is_fwd}\n"
        f"Keep sending, or tap <b>[✅ Done Uploading]</b> when finished.",
        reply_markup=batch_collecting_keyboard(),
        parse_mode="HTML"
    )


@router.message(BatchUploadWizard.collecting_files, Command("done"))
@router.callback_query(BatchUploadWizard.collecting_files, F.data == "batch:done")
async def on_batch_done(event: Message | CallbackQuery, state: FSMContext):
    data = await state.get_data()
    count = data.get("batch_count", 0)
    files = data.get("batch_files", [])

    file_list_str = "\n".join([f"  • {name}" for name in files[:10]])
    if len(files) > 10:
        file_list_str += f"\n  <i>...and {len(files) - 10} more</i>"

    summary_text = (
        f"🎉 <b>Batch Upload Complete!</b>\n\n"
        f"📁 Total Files Saved: <b>{count}</b>\n"
        f"{file_list_str if count > 0 else '<i>(No files were added)</i>'}\n\n"
        f"All files are now organized in your Knowledge Base and ready for AI access! 🚀"
    )

    if isinstance(event, CallbackQuery):
        await event.message.edit_text(summary_text, parse_mode="HTML")
        await event.answer()
    else:
        await event.reply(summary_text, parse_mode="HTML")

    await state.clear()


@router.callback_query(BatchUploadWizard.collecting_files, F.data == "batch:cancel")
async def on_batch_cancel(cb: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    count = data.get("batch_count", 0)
    await state.clear()
    await cb.message.edit_text(f"🛑 <b>Batch upload ended.</b> ({count} files previously saved remain in your database).", parse_mode="HTML")
    await cb.answer()


# ====================================================================
# SINGLE FILE UPLOAD WIZARD (Default when document is sent)
# ====================================================================

@router.message(F.document)
async def handle_document(message: Message, state: FSMContext, bot: Bot):
    doc: Document = message.document
    # Size check
    if doc.file_size and doc.file_size > MAX_FILE_SIZE_BYTES:
        mb = MAX_FILE_SIZE_BYTES // (1024 * 1024)
        await message.reply(f"⚠️ File is too large! Maximum allowed size is <b>{mb} MB</b>. Please compress and try again.", parse_mode="HTML")
        return
    # MIME type check
    if doc.mime_type not in SUPPORTED_MIME_TYPES:
        await message.reply("⚠️ Unsupported file type. Please send a <b>PDF</b>, <b>PPTX</b>, or <b>DOCX</b> file.", parse_mode="HTML")
        return

    # Forward file to central storage channel
    forwarded = await bot.forward_message(chat_id=STORAGE_CHANNEL_ID, from_chat_id=message.chat.id, message_id=message.message_id)

    # Save temp data to FSM state
    await state.update_data(
        file_name=doc.file_name or "unknown",
        mime_type=doc.mime_type,
        file_size_bytes=doc.file_size or 0,
        telegram_file_id=doc.file_id,
        telegram_chat_id=STORAGE_CHANNEL_ID,
        telegram_message_id=forwarded.message_id,
    )

    # Fetch user's courses
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    if not kb:
        await message.reply("Please start the bot first with /start")
        return

    courses = repo.list_courses(kb["id"])
    await state.update_data(kb_id=kb["id"], owner_id=kb["owner_id"])

    await message.reply(
        f"📁 Got it! <b>{doc.file_name}</b>\n\nWhich course does this file belong to?",
        reply_markup=course_keyboard(courses),
        parse_mode="HTML"
    )
    await state.set_state(UploadWizard.waiting_for_course_selection)


# ---- Step 1: Course selection ------------------------------------
@router.callback_query(UploadWizard.waiting_for_course_selection, F.data.startswith("course:"))
async def on_course_selected(cb: CallbackQuery, state: FSMContext):
    course_id = cb.data.split(":", 1)[1]
    if course_id == "new":
        await cb.message.edit_text("✍️ Enter the <b>Course Code</b> (e.g. <code>CSE215</code>):", parse_mode="HTML")
        await state.set_state(UploadWizard.waiting_for_new_course_code)
    else:
        await state.update_data(course_id=course_id, is_new_course=False)
        await cb.message.edit_text("Which exam is this file related to?", reply_markup=exam_type_keyboard())
        await state.set_state(UploadWizard.waiting_for_exam_type)
    await cb.answer()


@router.message(UploadWizard.waiting_for_new_course_code)
async def on_new_course_code(message: Message, state: FSMContext):
    code = message.text.strip().upper()
    await state.update_data(new_course_code=code)
    await message.reply(f"✍️ Now enter the <b>Course Name</b> for <code>{code}</code> (e.g. <code>Data Structures</code>):", parse_mode="HTML")
    await state.set_state(UploadWizard.waiting_for_new_course_name)


@router.message(UploadWizard.waiting_for_new_course_name)
async def on_new_course_name(message: Message, state: FSMContext):
    data = await state.get_data()
    course = repo.get_or_create_course(
        kb_id=data["kb_id"], owner_id=data["owner_id"],
        course_code=data["new_course_code"], course_name=message.text.strip(), semester=None
    )
    await state.update_data(course_id=course["id"], is_new_course=True)
    await message.reply("Which exam is this file related to?", reply_markup=exam_type_keyboard())
    await state.set_state(UploadWizard.waiting_for_exam_type)


# ---- Step 2: Exam type ------------------------------------------
@router.callback_query(UploadWizard.waiting_for_exam_type, F.data.startswith("exam:"))
async def on_exam_type(cb: CallbackQuery, state: FSMContext):
    exam_type = cb.data.split(":", 1)[1]
    await state.update_data(exam_type=exam_type)
    await cb.message.edit_text("What type of file is this?", reply_markup=file_category_keyboard())
    await state.set_state(UploadWizard.waiting_for_file_category)
    await cb.answer()


# ---- Step 3: File category --------------------------------------
@router.callback_query(UploadWizard.waiting_for_file_category, F.data.startswith("cat:"))
async def on_file_category(cb: CallbackQuery, state: FSMContext):
    category = cb.data.split(":", 1)[1]
    await state.update_data(file_category=category)
    await cb.message.edit_text(
        "🏷️ Optional: Enter a <b>topic</b> for this file (e.g. <code>Linked Lists</code>)\nor skip:",
        reply_markup=skip_topic_keyboard(), parse_mode="HTML"
    )
    await state.set_state(UploadWizard.waiting_for_topic)
    await cb.answer()


# ---- Step 4: Topic (optional) ------------------------------------
@router.callback_query(UploadWizard.waiting_for_topic, F.data == "topic:skip")
async def on_topic_skip(cb: CallbackQuery, state: FSMContext):
    await state.update_data(topic=None)
    await _show_confirmation(cb.message, state)
    await state.set_state(UploadWizard.confirming_metadata)
    await cb.answer()


@router.message(UploadWizard.waiting_for_topic)
async def on_topic_text(message: Message, state: FSMContext):
    await state.update_data(topic=message.text.strip())
    await _show_confirmation(message, state)
    await state.set_state(UploadWizard.confirming_metadata)


async def _show_confirmation(msg, state: FSMContext):
    data = await state.get_data()
    text = (
        f"📋 <b>Confirm File Details</b>\n\n"
        f"📄 <b>File:</b> {data['file_name']}\n"
        f"📚 <b>Course ID:</b> {data.get('new_course_code', data['course_id'][:8] + '...')}\n"
        f"📝 <b>Exam:</b> {EXAM_LABEL.get(data['exam_type'], data['exam_type'])}\n"
        f"🗂️ <b>Category:</b> {CAT_LABEL.get(data['file_category'], data['file_category'])}\n"
        f"🏷️ <b>Topic:</b> {data.get('topic') or '—'}\n"
    )
    await msg.answer(text, reply_markup=confirm_keyboard(), parse_mode="HTML")


# ---- Step 5: Confirm & Save -------------------------------------
@router.callback_query(UploadWizard.confirming_metadata, F.data == "confirm:yes")
async def on_confirm(cb: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    repo.save_file_metadata({
        "owner_id": data["owner_id"],
        "knowledge_base_id": data["kb_id"],
        "course_id": data["course_id"],
        "telegram_file_id": data["telegram_file_id"],
        "telegram_chat_id": data["telegram_chat_id"],
        "telegram_message_id": data["telegram_message_id"],
        "file_name": data["file_name"],
        "mime_type": data["mime_type"],
        "file_size_bytes": data["file_size_bytes"],
        "exam_type": data["exam_type"],
        "file_category": data["file_category"],
        "topic": data.get("topic"),
    })
    await cb.message.edit_text(
        f"✅ <b>File saved successfully!</b>\n\n"
        f"📄 {data['file_name']} is now part of your knowledge base.\n"
        f"Use ChatGPT or Gemini to study from it! (/connect to set up)",
        parse_mode="HTML"
    )
    await state.clear()
    await cb.answer()


@router.callback_query(F.data == "cancel")
async def on_cancel(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.message.edit_text("❌ Cancelled. Send a file anytime to start again.")
    await cb.answer()
