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


def oauth_approve_keyboard(state: str) -> InlineKeyboardMarkup:
    """Sent to Telegram when an AI client requests access."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Allow Access",  callback_data=f"oauth_approve:{state}")
    builder.button(text="❌ Deny",          callback_data=f"oauth_deny:{state}")
    builder.adjust(2)
    return builder.as_markup()


def batch_collecting_keyboard() -> InlineKeyboardMarkup:
    """Shown while collecting files in batch mode."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Done Uploading", callback_data="batch:done")
    builder.button(text="❌ Cancel Batch",   callback_data="batch:cancel")
    builder.adjust(2)
    return builder.as_markup()
