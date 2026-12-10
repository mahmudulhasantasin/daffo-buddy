"""File upload handler — Single file wizard, Batch upload wizard, and Photo-to-PDF."""
import io
import logging
from pathlib import Path
from PIL import Image
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, Document, BufferedInputFile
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
}

SUPPORTED_IMAGE_MIMES = {
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
    "image/bmp",
    "image/tiff",
}

LEGACY_BINARY_MIMES = {
    "application/msword": ".doc → .docx",
    "application/vnd.ms-powerpoint": ".ppt → .pptx",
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


def _image_pdf_filename(original_name: str | None, message_id: int) -> str:
    """Return a .pdf filename derived from an uploaded image document's name."""
    if original_name:
        stem = Path(original_name).stem.strip()
        if stem:
            return f"{stem}.pdf"
    return f"image_{message_id}.pdf"


async def _upload_photo_as_pdf_to_channel(bot: Bot, photo_file_id: str, file_name: str) -> tuple[str, int, int]:
    """Download Telegram photo/image, convert to PDF in RAM, and upload to storage channel."""
    raw_buf = io.BytesIO()
    await bot.download(photo_file_id, destination=raw_buf)
    raw_buf.seek(0)
    img = Image.open(raw_buf)
    if img.mode in ("RGBA", "P", "LA"):
        img = img.convert("RGB")
    pdf_buf = io.BytesIO()
    img.save(pdf_buf, format="PDF")
    pdf_bytes = pdf_buf.getvalue()

    sent = await bot.send_document(
        chat_id=STORAGE_CHANNEL_ID,
        document=BufferedInputFile(pdf_bytes, filename=file_name),
        caption=f"📷 Converted whiteboard/note photo: {file_name}",
    )
    return sent.document.file_id, len(pdf_bytes), sent.message_id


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
        "Upload multiple files or photos (or forward them from other channels/chats) to the <b>same course</b> all at once!\n\n"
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

    kb_id = data["kb_id"]
    courses = repo.list_courses(kb_id)
    c_info = next((c for c in courses if c["id"] == data["course_id"]), None)
    course_label = f"{c_info['course_code']} ({c_info['course_name']})" if c_info else "Selected Course"

    await cb.message.edit_text(
        f"🚀 <b>Batch Upload Mode is now ACTIVE!</b>\n\n"
        f"📚 <b>Course:</b> {course_label}\n"
        f"📝 <b>Exam:</b> {EXAM_LABEL.get(data['exam_type'], data['exam_type'])}\n"
        f"🗂️ <b>Category:</b> {CAT_LABEL.get(category, category)}\n\n"
        f"📥 <b>Now send or FORWARD as many files or photos as you want!</b>\n"
        f"• Direct PDF / PPTX / DOCX uploads (≤ 10 MB)\n"
        f"• Whiteboard / note photos (auto-converted to PDF)\n"
        f"• Forwarded files from channels, CR groups, or chats\n\n"
        f"When finished, tap <b>✅ Done Uploading</b> or send <code>/done</code>.",
        reply_markup=batch_collecting_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(BatchUploadWizard.collecting_files)
    await cb.answer()


async def _save_batch_image_as_pdf(
    message: Message, state: FSMContext, bot: Bot, file_id: str, file_name: str, label: str
) -> None:
    """Convert a Telegram photo or image document to PDF and save it in batch mode."""
    data = await state.get_data()
    tg_file_id, size_bytes, msg_id = await _upload_photo_as_pdf_to_channel(bot, file_id, file_name)

    repo.save_file_metadata({
        "owner_id": data["owner_id"],
        "knowledge_base_id": data["kb_id"],
        "course_id": data["course_id"],
        "telegram_file_id": tg_file_id,
        "telegram_chat_id": STORAGE_CHANNEL_ID,
        "telegram_message_id": msg_id,
        "file_name": file_name,
        "mime_type": "application/pdf",
        "file_size_bytes": size_bytes,
        "exam_type": data["exam_type"],
        "file_category": data["file_category"],
        "topic": None,
    })

    batch_count = data.get("batch_count", 0) + 1
    batch_files = data.get("batch_files", [])
    batch_files.append(file_name)
    await state.update_data(batch_count=batch_count, batch_files=batch_files)
    await message.reply(
        f"✅ <b>({batch_count}) {label}:</b> <code>{file_name}</code>\n"
        f"Keep sending, or tap <b>[✅ Done Uploading]</b> when finished.",
        reply_markup=batch_collecting_keyboard(),
        parse_mode="HTML",
    )


@router.message(BatchUploadWizard.collecting_files, F.document)
async def on_batch_file_received(message: Message, state: FSMContext, bot: Bot):
    doc: Document = message.document
    data = await state.get_data()

    if doc.file_size and doc.file_size > MAX_FILE_SIZE_BYTES:
        mb = MAX_FILE_SIZE_BYTES // (1024 * 1024)
        await message.reply(f"⚠️ Skipped <code>{doc.file_name}</code>: Exceeds <b>{mb} MB</b> limit.", parse_mode="HTML")
        return

    if doc.mime_type in LEGACY_BINARY_MIMES:
        await message.reply(
            f"⚠️ Skipped <code>{doc.file_name}</code>: Legacy format ({LEGACY_BINARY_MIMES[doc.mime_type]}). "
            f"Please convert to modern .pptx/.docx or PDF first.",
            parse_mode="HTML",
        )
        return

    if doc.mime_type in SUPPORTED_IMAGE_MIMES:
        pdf_name = _image_pdf_filename(doc.file_name, message.message_id)
        await _save_batch_image_as_pdf(message, state, bot, doc.file_id, pdf_name, "Saved Image as PDF")
        return

    if doc.mime_type not in SUPPORTED_MIME_TYPES:
        await message.reply(
            f"⚠️ Skipped <code>{doc.file_name}</code>: Unsupported format (must be PDF, PPTX, DOCX, or an image).",
            parse_mode="HTML",
        )
        return

    forwarded = await bot.forward_message(
        chat_id=STORAGE_CHANNEL_ID,
        from_chat_id=message.chat.id,
        message_id=message.message_id
    )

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


@router.message(BatchUploadWizard.collecting_files, F.photo)
async def on_batch_photo_received(message: Message, state: FSMContext, bot: Bot):
    photo = message.photo[-1]
    file_name = f"photo_{message.message_id}.pdf"
    await _save_batch_image_as_pdf(message, state, bot, photo.file_id, file_name, "Saved Photo as PDF")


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
# SINGLE FILE & PHOTO UPLOAD WIZARD
# ====================================================================

@router.message(F.document)
async def handle_document(message: Message, state: FSMContext):
    doc: Document = message.document

    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    if not kb:
        await message.reply("Please start the bot first with /start")
        return

    if doc.file_size and doc.file_size > MAX_FILE_SIZE_BYTES:
        mb = MAX_FILE_SIZE_BYTES // (1024 * 1024)
        await message.reply(f"⚠️ File is too large! Maximum allowed size is <b>{mb} MB</b>. Please compress and try again.", parse_mode="HTML")
        return

    if doc.mime_type in LEGACY_BINARY_MIMES:
        await message.reply(
            f"⚠️ Legacy format not supported ({LEGACY_BINARY_MIMES[doc.mime_type]}). "
            f"Please save/export as modern <b>.pptx</b>, <b>.docx</b>, or <b>.pdf</b> and resend.",
            parse_mode="HTML",
        )
        return

    if doc.mime_type in SUPPORTED_IMAGE_MIMES:
        pdf_name = _image_pdf_filename(doc.file_name, message.message_id)
        await state.update_data(
            is_photo=True,
            photo_file_id=doc.file_id,
            file_name=pdf_name,
            mime_type="application/pdf",
            file_size_bytes=doc.file_size or 0,
            kb_id=kb["id"],
            owner_id=kb["owner_id"],
        )
        courses = repo.list_courses(kb["id"])
        await message.reply(
            f"🖼️ Got your image <b>{doc.file_name or 'image'}</b>! It will be saved as PDF <b>{pdf_name}</b>.\n\nWhich course does it belong to?",
            reply_markup=course_keyboard(courses),
            parse_mode="HTML",
        )
        await state.set_state(UploadWizard.waiting_for_course_selection)
        return

    if doc.mime_type not in SUPPORTED_MIME_TYPES:
        await message.reply(
            "⚠️ Unsupported file type. Please send a <b>PDF</b>, <b>PPTX</b>, <b>DOCX</b>, or <b>image</b> file.",
            parse_mode="HTML",
        )
        return

    await state.update_data(
        is_photo=False,
        file_name=doc.file_name or "unknown",
        mime_type=doc.mime_type,
        file_size_bytes=doc.file_size or 0,
        telegram_file_id=doc.file_id,
        source_chat_id=message.chat.id,
        source_message_id=message.message_id,
        kb_id=kb["id"],
        owner_id=kb["owner_id"],
    )

    courses = repo.list_courses(kb["id"])
    await message.reply(
        f"📁 Got it! <b>{doc.file_name}</b>\n\nWhich course does this file belong to?",
        reply_markup=course_keyboard(courses),
        parse_mode="HTML"
    )
    await state.set_state(UploadWizard.waiting_for_course_selection)


@router.message(F.photo)
async def handle_photo(message: Message, state: FSMContext):
    kb = repo.get_knowledge_base_by_telegram_id(message.from_user.id)
    if not kb:
        await message.reply("Please start the bot first with /start")
        return

    photo = message.photo[-1]
    file_name = f"note_photo_{message.message_id}.pdf"
    await state.update_data(
        is_photo=True,
        photo_file_id=photo.file_id,
        file_name=file_name,
        mime_type="application/pdf",
        file_size_bytes=photo.file_size or 0,
        kb_id=kb["id"],
        owner_id=kb["owner_id"],
    )

    courses = repo.list_courses(kb["id"])
    await message.reply(
        f"📷 Got your photo! It will be saved as PDF <b>{file_name}</b>.\n\nWhich course does it belong to?",
        reply_markup=course_keyboard(courses),
        parse_mode="HTML",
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
        data = await state.get_data()
        courses = repo.list_courses(data["kb_id"])
        c_info = next((c for c in courses if c["id"] == course_id), None)
        course_label = f"{c_info['course_code']} — {c_info['course_name']}" if c_info else course_id[:8]
        await state.update_data(course_id=course_id, course_display=course_label, is_new_course=False)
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
    await state.update_data(
        course_id=course["id"],
        course_display=f"{course['course_code']} — {course['course_name']}",
        is_new_course=True,
    )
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
    course_label = data.get("course_display") or data.get("new_course_code") or data["course_id"][:8]
    text = (
        f"📋 <b>Confirm File Details</b>\n\n"
        f"📄 <b>File:</b> {data['file_name']}\n"
        f"📚 <b>Course:</b> {course_label}\n"
        f"📝 <b>Exam:</b> {EXAM_LABEL.get(data['exam_type'], data['exam_type'])}\n"
        f"🗂️ <b>Category:</b> {CAT_LABEL.get(data['file_category'], data['file_category'])}\n"
        f"🏷️ <b>Topic:</b> {data.get('topic') or '—'}\n"
    )
    await msg.answer(text, reply_markup=confirm_keyboard(), parse_mode="HTML")


# ---- Step 5: Confirm / Edit / Save ------------------------------
@router.callback_query(UploadWizard.confirming_metadata, F.data == "confirm:edit")
async def on_confirm_edit(cb: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    courses = repo.list_courses(data["kb_id"])
    await cb.message.edit_text(
        f"✏️ Editing metadata for <b>{data['file_name']}</b>.\n\nWhich course does this file belong to?",
        reply_markup=course_keyboard(courses),
        parse_mode="HTML",
    )
    await state.set_state(UploadWizard.waiting_for_course_selection)
    await cb.answer()


@router.callback_query(UploadWizard.confirming_metadata, F.data == "confirm:yes")
async def on_confirm(cb: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()

    if data.get("is_photo"):
        tg_file_id, size_bytes, tg_msg_id = await _upload_photo_as_pdf_to_channel(
            bot, data["photo_file_id"], data["file_name"]
        )
    else:
        forwarded = await bot.forward_message(
            chat_id=STORAGE_CHANNEL_ID,
            from_chat_id=data["source_chat_id"],
            message_id=data["source_message_id"],
        )
        tg_file_id = data["telegram_file_id"]
        size_bytes = data["file_size_bytes"]
        tg_msg_id = forwarded.message_id

    repo.save_file_metadata({
        "owner_id": data["owner_id"],
        "knowledge_base_id": data["kb_id"],
        "course_id": data["course_id"],
        "telegram_file_id": tg_file_id,
        "telegram_chat_id": STORAGE_CHANNEL_ID,
        "telegram_message_id": tg_msg_id,
        "file_name": data["file_name"],
        "mime_type": data["mime_type"],
        "file_size_bytes": size_bytes,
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
