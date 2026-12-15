"""Shared file filtering, search, and content-inspection helpers for MCP & REST."""
from __future__ import annotations
from typing import Optional
from database import repository as repo
from server.services.screenshot import (
    extract_screenshots,
    find_screenshot_by_code,
    is_screenshot_expired,
    latest_screenshot,
    parse_screenshot_topic,
    screenshot_remaining_seconds,
)
from server.services.signed_url import generate_signed_download_url, generate_signed_preview_url
from server.services.telegram import fetch_telegram_file_bytes
from server.services.text_extract import extract_docx_text, inspect_pptx

PPTX_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

CATEGORY_ALIASES = {
    "slide": "lecture_slide",
    "slides": "lecture_slide",
    "lecture": "lecture_slide",
    "note": "class_note",
    "notes": "class_note",
    "question": "previous_question",
    "questions": "previous_question",
    "qb": "previous_question",
    "lab": "lab_report",
    "book": "book_reference",
    "reference": "book_reference",
}


def normalize_file_category(file_category: Optional[str]) -> Optional[str]:
    if not file_category:
        return None
    clean = file_category.strip().lower().replace(" ", "_")
    return CATEGORY_ALIASES.get(clean, clean)


def screenshot_expired(f: dict) -> bool:
    """True when the row is a temporary screenshot past its expiry."""
    return is_screenshot_expired(parse_screenshot_topic(f.get("topic")))


def file_to_info(f: dict) -> dict:
    """Convert DB file row to safe AI-facing dict (no Telegram internals)."""
    shot = parse_screenshot_topic(f.get("topic"))
    return {
        "file_id": f["id"],
        "file_name": f["file_name"],
        "mime_type": f["mime_type"],
        "file_size_bytes": f["file_size_bytes"],
        "exam_type": f["exam_type"],
        "file_category": f["file_category"],
        "topic": f.get("topic"),
        "course_code": f.get("courses", {}).get("course_code", ""),
        "course_name": f.get("courses", {}).get("course_name", ""),
        "uploaded_at": str(f["uploaded_at"]),
        # Temporary-screenshot identity (None for ordinary files). The bot
        # shows the student this ID, e.g. SHOT-A3K9, to reference it in chat.
        "screenshot_id": shot["screenshot_id"] if shot else None,
        "screenshot_expires_at": shot["expires_at"] if shot else None,
        "screenshot_remaining_seconds": screenshot_remaining_seconds(shot) if shot else None,
        "is_temporary_screenshot": bool(shot),
        "download_url": generate_signed_download_url(f["id"]),
        "preview_url_template": generate_signed_preview_url(f["id"]),
    }


def resolve_course_id(kb_id: str, course_code: Optional[str]) -> Optional[str]:
    """Match a course_code case/space-insensitively, falling back to partial course_name match."""
    if not course_code:
        return None
    courses = repo.list_courses(kb_id)
    clean = course_code.replace(" ", "").upper()
    exact = [c for c in courses if c["course_code"].replace(" ", "").upper() == clean]
    if exact:
        return exact[0]["id"]
    loose = [
        c for c in courses
        if clean in c["course_code"].replace(" ", "").upper()
        or clean in (c.get("course_name") or "").upper()
    ]
    return loose[0]["id"] if loose else None


def filter_kb_files(
    kb_id: str,
    course_code: Optional[str] = None,
    exam_type: Optional[str] = None,
    file_category: Optional[str] = None,
) -> list[dict]:
    """List files in a KB applying normalized course/exam/category filters."""
    course_id = resolve_course_id(kb_id, course_code)
    if course_code and course_id is None:
        return []
    norm_exam = exam_type.strip().lower() if exam_type else None
    norm_cat = normalize_file_category(file_category)
    files = repo.list_files(kb_id, course_id=course_id, exam_type=norm_exam, file_category=norm_cat)
    # Expired temporary screenshots are gone for all normal purposes.
    return [file_to_info(f) for f in files if not screenshot_expired(f)]


def search_kb_files(kb_id: str, query: str) -> list[dict]:
    """Search files by substring across file_name, topic, course_code, course_name, exam_type, category."""
    all_files = repo.list_files(kb_id)
    q = query.strip().lower()
    matched = [
        f for f in all_files
        if not screenshot_expired(f)
        and (
            q in (f.get("file_name") or "").lower()
            or q in (f.get("topic") or "").lower()
            or q in (f.get("exam_type") or "").lower()
            or q in (f.get("file_category") or "").lower()
            or q in (f.get("courses", {}).get("course_code") or "").lower()
            or q in (f.get("courses", {}).get("course_name") or "").lower()
        )
    ]
    return [file_to_info(f) for f in matched]


def list_screenshot_files(kb_id: str, include_expired: bool = False) -> list[tuple[dict, dict]]:
    """[(row, parsed), ...] temporary screenshots in a KB, newest first."""
    return extract_screenshots(repo.list_files(kb_id), include_expired=include_expired)


def resolve_screenshot(kb_id: str, code: Optional[str] = None) -> tuple[Optional[dict], Optional[dict], str]:
    """Resolve a screenshot by ID/code, or the latest unexpired one if code is None.

    Returns (row, parsed, status) where status is one of
    'ok' | 'latest' | 'expired' | 'not_found'. When status is 'expired',
    row is None and parsed describes the expired screenshot.
    """
    files = repo.list_files(kb_id)
    if code:
        row, parsed = find_screenshot_by_code(files, code, include_expired=True)
        if row is None:
            return None, parsed, ("expired" if parsed else "not_found")
        if screenshot_expired(row):
            return None, parsed, "expired"
        return row, parsed, "ok"
    row, parsed = latest_screenshot(files)
    return (row, parsed, "latest") if row else (None, None, "not_found")


async def inspect_non_pdf_content(f: dict, info: dict) -> dict:
    """Populate extracted text and/or slide-image guidance for PPTX/DOCX files."""
    mime = f["mime_type"]
    if mime == PPTX_MIME:
        file_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])
        pptx_info = inspect_pptx(file_bytes)
        info["total_slides"] = pptx_info["total_slides"]
        info["slides_with_images"] = pptx_info["slides_with_images"]

        if pptx_info["full_text"] and pptx_info["slides_with_images"]:
            info["full_text"] = pptx_info["full_text"]
            info["delivery_method"] = "full_text_plus_slide_images"
            info["note"] = (
                f"Full slide text extracted ({pptx_info['total_slides']} slides). "
                f"Slides {pptx_info['slides_with_images']} also contain embedded diagrams/images — "
                "call 'preview_file_page' on those slide numbers to inspect visual diagrams."
            )
        elif pptx_info["full_text"]:
            info["full_text"] = pptx_info["full_text"]
            info["delivery_method"] = "full_text_extraction"
            info["note"] = "Complete slide text extracted. No chunking applied."
        elif pptx_info["slides_with_images"]:
            info["delivery_method"] = "slide_images"
            info["note"] = (
                f"This PPTX presentation consists of {pptx_info['total_slides']} slide images. "
                f"Call 'preview_file_page' with file_id='{f['id']}' and page_number (1 to {pptx_info['total_slides']}) "
                "to inspect and explain each slide image directly."
            )
        else:
            info["delivery_method"] = "download_url"
            info["note"] = "Use download_url to access this file."
        return info

    if mime == DOCX_MIME:
        file_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])
        extracted = extract_docx_text(file_bytes)
        if extracted:
            info["full_text"] = extracted
            info["delivery_method"] = "full_text_extraction"
            info["note"] = "Complete document text extracted. No chunking applied."
        else:
            info["delivery_method"] = "download_url"
            info["note"] = "No readable text found; use download_url."
        return info

    info["delivery_method"] = "download_url"
    info["note"] = (
        f"Format '{mime}' cannot be parsed directly in-memory; "
        "use download_url to access the file."
    )
    return info
