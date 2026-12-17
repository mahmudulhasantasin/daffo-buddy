"""Inline keyboard builders for the upload wizard."""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

EXAM_TYPES = [
    ("📝 Midterm", "exam:midterm"),
    ("📋 Final",   "exam:final"),
    ("📌 Both",    "exam:both"),
    ("❓ Quiz",    "exam:quiz"),
    ("📎 Other",   "exam:other"),
]

FILE_CATEGORIES = [
    ("🖥️ Lecture Slide",     "cat:lecture_slide"),
    ("📓 Class Note",         "cat:class_note"),
    ("❓ Previous Question",  "cat:previous_question"),
    ("📝 Assignment",         "cat:assignment"),
    ("🔬 Lab Report",         "cat:lab_report"),
    ("📚 Book / Reference",   "cat:book_reference"),
    ("📎 Other",              "cat:other"),
]


def course_keyboard(courses: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for c in courses:
        builder.button(
            text=f"{c['course_code']} — {c['course_name']}",
            callback_data=f"course:{c['id']}"
        )
    builder.button(text="➕ Add New Course", callback_data="course:new")
    builder.button(text="❌ Cancel",         callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()


def exam_type_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label, data in EXAM_TYPES:
        builder.button(text=label, callback_data=data)
    builder.button(text="❌ Cancel", callback_data="cancel")
    builder.adjust(2)
    return builder.as_markup()


def file_category_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label, data in FILE_CATEGORIES:
        builder.button(text=label, callback_data=data)
    builder.button(text="❌ Cancel", callback_data="cancel")
    builder.adjust(2)
    return builder.as_markup()


def confirm_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Confirm & Save", callback_data="confirm:yes")
    builder.button(text="✏️ Edit",           callback_data="confirm:edit")
    builder.button(text="❌ Cancel",          callback_data="cancel")
    builder.adjust(2)
    return builder.as_markup()


def skip_topic_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⏭️ Skip (No Topic)", callback_data="topic:skip")
    builder.button(text="❌ Cancel",           callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()


def oauth_approve_keyboard(session_id: str) -> InlineKeyboardMarkup:
    """Sent to Telegram when an AI client requests access (uses 36-byte UUID to stay <=64B callback limit)."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Allow Access",  callback_data=f"oauth_approve:{session_id}")
    builder.button(text="❌ Deny",          callback_data=f"oauth_deny:{session_id}")
    builder.adjust(2)
    return builder.as_markup()


def screenshot_duration_keyboard() -> InlineKeyboardMarkup:
    """Expiry choices shown right after a quick screenshot is received."""
    builder = InlineKeyboardBuilder()
    builder.button(text="⏱ 1 ঘণ্টা", callback_data="shotdur:3600")
    builder.button(text="⏱ 6 ঘণ্টা", callback_data="shotdur:21600")
    builder.button(text="⏱ 24 ঘণ্টা", callback_data="shotdur:86400")
    builder.button(text="📌 Permanent", callback_data="shotdur:never")
    builder.button(text="❌ Cancel", callback_data="shotcancel")
    builder.adjust(2)
    return builder.as_markup()


def screenshot_saved_keyboard(file_db_id: str) -> InlineKeyboardMarkup:
    """Actions available on a freshly saved screenshot (by DB file id)."""
    builder = InlineKeyboardBuilder()
    builder.button(text="📌 Permanent rakho", callback_data=f"shotperm:{file_db_id}")
    builder.button(text="🗑 Delete now", callback_data=f"shotdel:{file_db_id}")
    builder.adjust(2)
    return builder.as_markup()


def batch_collecting_keyboard() -> InlineKeyboardMarkup:
    """Shown while collecting files in batch mode."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Done Uploading", callback_data="batch:done")
    builder.button(text="❌ Cancel Batch",   callback_data="batch:cancel")
    builder.adjust(2)
    return builder.as_markup()
