"""7 MCP Tools for Daffo Buddy — async-safe ContextVar caller, strict ownership checks."""
from __future__ import annotations
import base64
from contextvars import ContextVar, Token
import json
import logging
from typing import List, Union, Optional, Dict, Any

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer
import mcp.types as types

from config import APP_NAME, MAX_INLINE_PDF_BYTES
from database import repository as repo
from server.services.access import resolve_accessible_kb, get_accessible_file
from server.services.file_service import (
    PPTX_MIME,
    file_to_info,
    filter_kb_files,
    list_screenshot_files,
    resolve_screenshot,
    search_kb_files,
    inspect_non_pdf_content,
)
from server.services.telegram import fetch_telegram_file_bytes
from server.services.file_preview import render_pdf_page_to_png
from server.services.text_extract import extract_pptx_slide_images

logger = logging.getLogger("daffo.mcp.tools")

# Request-scoped ContextVar prevents cross-user race conditions under concurrent HTTP calls.
_caller_ctx: ContextVar[Dict[str, Optional[str]]] = ContextVar(
    "daffo_mcp_caller", default={"user_id": None, "kb_id": None}
)


def create_mcp_server() -> MCPServer:
    """Create and return the configured MCP server."""
    app = MCPServer(APP_NAME)

    def set_caller(user_id: str | None, kb_id: str | None) -> Token:
        return _caller_ctx.set({"user_id": user_id, "kb_id": kb_id})

    def reset_caller(token: Token) -> None:
        _caller_ctx.reset(token)

    def get_caller() -> Dict[str, Optional[str]]:
        return _caller_ctx.get()

    app._set_caller = set_caller
    app._reset_caller = reset_caller

    # -----------------------------------------------------------------
    # Tool 1: get_knowledge_base
    # -----------------------------------------------------------------
    @app.tool(
        name="get_knowledge_base",
        description=(
            "Returns Knowledge Base info and available courses for a student. "
            "Call this first to discover courses and files. "
            "knowledge_id: optional student ID (e.g. 'UNI-ICM9V') for own/shared/public KBs."
        ),
    )
    async def get_knowledge_base(knowledge_id: Optional[str] = None) -> Dict[str, Any]:
        caller = get_caller()
        kb = resolve_accessible_kb(caller.get("user_id"), caller.get("kb_id"), knowledge_id)
        courses = repo.list_courses(kb["id"])
        file_count = repo.count_files_in_kb(kb["id"])
        return {
            "knowledge_id": kb["knowledge_id"],
            "visibility": kb["visibility"],
            "course_count": len(courses),
            "file_count": file_count,
            "courses": [
                {
                    "course_id": c["id"],
                    "course_code": c["course_code"],
                    "course_name": c["course_name"],
                }
                for c in courses
            ],
        }

    # -----------------------------------------------------------------
    # Tool 2: list_courses
    # -----------------------------------------------------------------
    @app.tool(
        name="list_courses",
        description="List all enrolled/saved academic courses. Optional knowledge_id (e.g. 'UNI-ICM9V').",
    )
    async def list_courses(knowledge_id: Optional[str] = None) -> List[Dict[str, Any]]:
        caller = get_caller()
        kb = resolve_accessible_kb(caller.get("user_id"), caller.get("kb_id"), knowledge_id)
        return repo.list_courses(kb["id"])

    # -----------------------------------------------------------------
    # Tool 3: list_files
    # -----------------------------------------------------------------
    @app.tool(
        name="list_files",
        description=(
            "List academic files (lecture slides, notes, assignments, question papers). "
            "Filtered by course_code (e.g. 'CSE 215'), exam_type (midterm/final/both/quiz/other), "
            "and/or file_category (lecture_slide/class_note/previous_question/assignment/lab_report/book_reference/other). "
            "Returns file metadata and download URLs. knowledge_id: optional student Knowledge ID."
        ),
    )
    async def list_files(
        course_code: Optional[str] = None,
        exam_type: Optional[str] = None,
        file_category: Optional[str] = None,
        knowledge_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        caller = get_caller()
        kb = resolve_accessible_kb(caller.get("user_id"), caller.get("kb_id"), knowledge_id)
        return filter_kb_files(kb["id"], course_code, exam_type, file_category)

    # -----------------------------------------------------------------
    # Tool 4: get_file_metadata
    # -----------------------------------------------------------------
    @app.tool(
        name="get_file_metadata",
        description="Get metadata and a signed download URL for a specific file by file_id.",
    )
    async def get_file_metadata(file_id: str) -> Dict[str, Any]:
        caller = get_caller()
        f = get_accessible_file(file_id, caller.get("user_id"))
        return file_to_info(f)

    # -----------------------------------------------------------------
    # Tool 5: get_original_file
    # -----------------------------------------------------------------
    @app.tool(
        name="get_original_file",
        description=(
            "Retrieve an original academic file. "
            "For PDFs <= 200 KB: returns inline binary (BlobResource). "
            "For larger PDFs: returns a signed download URL + page preview URLs. "
            "For PPTX/DOCX: returns full extracted text (no chunking) and lists slides containing diagrams. "
            "Always returns file metadata and a signed download URL."
        ),
    )
    async def get_original_file(
        file_id: str,
        include_binary: bool = True,
    ) -> List[Union[types.TextContent, types.EmbeddedResource]]:
        caller = get_caller()
        f = get_accessible_file(file_id, caller.get("user_id"))

        meta = file_to_info(f)
        content_blocks: List[Union[types.TextContent, types.EmbeddedResource]] = []

        # --- PPTX / DOCX: full text + diagram detection ---
        if f["mime_type"] != "application/pdf":
            try:
                await inspect_non_pdf_content(f, meta)
            except Exception as e:
                meta["delivery_method"] = "download_url"
                meta["extraction_error"] = str(e)
            content_blocks.append(types.TextContent(type="text", text=json.dumps(meta, indent=2, default=str)))
            return content_blocks

        # --- PDF: try inline binary first, fallback to URL + preview ---
        if include_binary:
            try:
                pdf_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])
                if len(pdf_bytes) <= MAX_INLINE_PDF_BYTES:
                    b64 = base64.b64encode(pdf_bytes).decode("ascii")
                    blob = types.BlobResourceContents(
                        uri=f"daffo-buddy://file/{file_id}",
                        mime_type="application/pdf",
                        blob=b64,
                    )
                    content_blocks.append(types.EmbeddedResource(type="resource", resource=blob))
                    meta["delivery_method"] = "inline_binary"
                    meta["binary_included"] = True
                else:
                    meta["delivery_method"] = "download_url"
                    meta["note"] = (
                        f"PDF is {len(pdf_bytes):,} bytes. "
                        "Use download_url to access the file, or preview_file_page to read pages as images."
                    )
            except Exception as e:
                meta["delivery_method"] = "download_url"
                meta["fetch_error"] = str(e)
        else:
            meta["delivery_method"] = "download_url"

        content_blocks.insert(0, types.TextContent(type="text", text=json.dumps(meta, indent=2, default=str)))
        return content_blocks

    # -----------------------------------------------------------------
    # Tool 6: preview_file_page
    # -----------------------------------------------------------------
    @app.tool(
        name="preview_file_page",
        description=(
            "Render or extract a specific page or slide of a PDF or PPTX file as image(s). "
            "Use this to inspect diagrams, circuit schematics, equations, tables, or lecture slides. "
            "file_id: ID of the file. page_number: slide or page number (starting at 1). scale: 1.0-4.0 (PDF default 2.0)."
        ),
    )
    async def preview_file_page(
        file_id: str,
        page_number: int = 1,
        scale: float = 2.0,
    ) -> List[Union[types.TextContent, types.ImageContent]]:
        caller = get_caller()
        f = get_accessible_file(file_id, caller.get("user_id"))
        file_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])

        if f["mime_type"] == "application/pdf":
            png_bytes, p_num, total_pages = render_pdf_page_to_png(file_bytes, page_number, scale)
            b64 = base64.b64encode(png_bytes).decode("ascii")
            return [
                types.TextContent(type="text", text=json.dumps({
                    "file_id": file_id,
                    "file_name": f["file_name"],
                    "page_number": p_num,
                    "total_pages": total_pages,
                    "image_format": "image/png",
                }, indent=2)),
                types.ImageContent(type="image", data=b64, mimeType="image/png"),
            ]

        if f["mime_type"] == PPTX_MIME:
            images, slide_text, total_slides = extract_pptx_slide_images(file_bytes, page_number)
            if not images and not slide_text:
                raise ValueError(f"No image or text found on slide {page_number}.")
            blocks: List[Union[types.TextContent, types.ImageContent]] = [
                types.TextContent(type="text", text=json.dumps({
                    "file_id": file_id,
                    "file_name": f["file_name"],
                    "page_number": page_number,
                    "total_pages": total_slides,
                    "image_count": len(images),
                    "slide_text": slide_text or None,
                }, indent=2)),
            ]
            for blob_bytes, img_mime in images:
                b64 = base64.b64encode(blob_bytes).decode("ascii")
                blocks.append(types.ImageContent(type="image", data=b64, mimeType=img_mime))
            return blocks

        raise ValueError("Page preview is only available for PDF and PPTX files.")

    # -----------------------------------------------------------------
    # Tool 7: search_files
    # -----------------------------------------------------------------
    @app.tool(
        name="search_files",
        description=(
            "Search files by keyword in file name, course, category, exam type, or topic. "
            "Returns matching files with metadata and download URLs. "
            "knowledge_id: optional student ID (e.g. 'UNI-ICM9V')."
        ),
    )
    async def search_files(query: str, knowledge_id: Optional[str] = None) -> List[Dict[str, Any]]:
        caller = get_caller()
        kb = resolve_accessible_kb(caller.get("user_id"), caller.get("kb_id"), knowledge_id)
        return search_kb_files(kb["id"], query)

    # -----------------------------------------------------------------
    # Tool 8: list_screenshots
    # -----------------------------------------------------------------
    @app.tool(
        name="list_screenshots",
        description=(
            "List the student's TEMPORARY screenshots (quick captures sent with /shot in "
            "Telegram), newest first. Each has a short screenshot_id like 'SHOT-A3K9' that "
            "the student can quote in chat, plus its expiry time. Expired screenshots are "
            "hidden unless include_expired=true. knowledge_id: optional student Knowledge ID."
        ),
    )
    async def list_screenshots(
        include_expired: bool = False,
        knowledge_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        caller = get_caller()
        kb = resolve_accessible_kb(caller.get("user_id"), caller.get("kb_id"), knowledge_id)
        return [file_to_info(row) for row, _parsed in list_screenshot_files(kb["id"], include_expired=include_expired)]

    # -----------------------------------------------------------------
    # Tool 9: get_screenshot
    # -----------------------------------------------------------------
    @app.tool(
        name="get_screenshot",
        description=(
            "Fetch ONE temporary screenshot as an image for vision analysis. Pass the "
            "screenshot_id the student quotes (e.g. 'SHOT-A3K9', or just 'A3K9') — this is "
            "how you pick the exact screenshot when several were sent. Omit code to get the "
            "latest unexpired screenshot (when the student says 'my latest/last screenshot'). "
            "Returns the page image plus its ID, caption and expiry. If it has expired, say "
            "so and ask the student to send a new one with /shot in Telegram. "
            "knowledge_id: optional student Knowledge ID."
        ),
    )
    async def get_screenshot(
        code: Optional[str] = None,
        knowledge_id: Optional[str] = None,
    ) -> List[Union[types.TextContent, types.ImageContent]]:
        caller = get_caller()
        kb = resolve_accessible_kb(caller.get("user_id"), caller.get("kb_id"), knowledge_id)
        row, parsed, status = resolve_screenshot(kb["id"], code)
        if status == "expired" and parsed:
            raise ValueError(
                f"Screenshot {parsed['screenshot_id']} expired at {parsed['expires_at']}. "
                "Tell the student to send a new screenshot with /shot in Telegram."
            )
        if row is None:
            active = [p["screenshot_id"] for _r, p in list_screenshot_files(kb["id"])]
            hint = f" Active screenshot IDs: {', '.join(active)}." if active else ""
            raise ValueError(
                "No active temporary screenshot found."
                f"{hint} Ask the student to send one with /shot in Telegram, then quote its ID."
            )

        info = file_to_info(row)
        info["screenshot_status"] = status
        info["screenshot_caption"] = parsed["caption"] if parsed else None
        if row.get("mime_type") != "application/pdf":
            return [types.TextContent(type="text", text=json.dumps(info, indent=2, default=str))]

        pic_bytes = await fetch_telegram_file_bytes(row["telegram_file_id"])
        png_bytes, p_num, total_pages = render_pdf_page_to_png(pic_bytes, 1, 2.0)
        return [
            types.TextContent(type="text", text=json.dumps(info, indent=2, default=str)),
            types.ImageContent(type="image", data=base64.b64encode(png_bytes).decode("ascii"), mimeType="image/png"),
        ]

    return app
