"""Shared file filtering, search, and content-inspection helpers for MCP & REST."""
from __future__ import annotations
from typing import Optional
from database import repository as repo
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


def file_to_info(f: dict) -> dict:
    """Convert DB file row to safe AI-facing dict (no Telegram internals)."""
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
    return [file_to_info(f) for f in files]


def search_kb_files(kb_id: str, query: str) -> list[dict]:
    """Search files by substring across file_name, topic, course_code, course_name, exam_type, category."""
    all_files = repo.list_files(kb_id)
    q = query.strip().lower()
    matched = [
        f for f in all_files
        if q in (f.get("file_name") or "").lower()
        or q in (f.get("topic") or "").lower()
        or q in (f.get("exam_type") or "").lower()
        or q in (f.get("file_category") or "").lower()
        or q in (f.get("courses", {}).get("course_code") or "").lower()
        or q in (f.get("courses", {}).get("course_name") or "").lower()
    ]
    return [file_to_info(f) for f in matched]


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
