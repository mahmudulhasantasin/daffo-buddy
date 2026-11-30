"""7 MCP Tools for Daffo Buddy — authenticated, ownership-checked."""
from __future__ import annotations
import base64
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
from server.services.signed_url import generate_signed_download_url, generate_signed_preview_url
from server.services.telegram import fetch_telegram_file_bytes
from server.services.file_preview import render_pdf_page_to_png
from server.services.text_extract import extract_text

logger = logging.getLogger("daffo.mcp.tools")


def _file_to_info(f: dict) -> dict:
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


def create_mcp_server(caller_user_id_getter=None) -> MCPServer:
    """Create and return the configured MCP server.

    caller_user_id_getter: optional callable(request) → user_id str | None
    For HTTP transport, inject from OAuth middleware.
    """
    app = MCPServer(APP_NAME)

    # We store caller user_id in a context var set by middleware
    _caller: dict = {"user_id": None, "kb_id": None}

    def set_caller(user_id: str | None, kb_id: str | None):
        _caller["user_id"] = user_id
        _caller["kb_id"] = kb_id

    app._set_caller = set_caller  # exposed for middleware to call

    def _resolve_kb(knowledge_id: Optional[str] = None) -> tuple[str, str | None]:
        """Resolve (kb_id, owner_id) from OAuth token, knowledge_id, or single-user fallback."""
        if _caller.get("kb_id"):
            return _caller["kb_id"], _caller.get("user_id")
        if knowledge_id:
            kb = repo.get_knowledge_base_by_kid(knowledge_id.strip().upper())
            if kb:
                return kb["id"], kb.get("owner_id")
            raise ValueError(f"Knowledge ID '{knowledge_id}' not found.")
        # Single-user fallback: if only 1 user exists in DB, use their knowledge base automatically
        from supabase import create_client
        from config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
        db = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
        all_kbs = db.table("knowledge_bases").select("*").order("created_at", desc=True).limit(2).execute().data
        if len(all_kbs) == 1:
            return all_kbs[0]["id"], all_kbs[0].get("owner_id")
        raise ValueError(
            "Please provide your Knowledge ID (e.g. UNI-ICM9V) or specify which user's files you want to access."
        )

    # -----------------------------------------------------------------
    # Tool 1: get_knowledge_base
    # -----------------------------------------------------------------
    @app.tool(
        name="get_knowledge_base",
        description=(
            "Returns Knowledge Base info and available courses for a student. "
            "Call this first to discover courses and files. "
            "knowledge_id: optional student ID (e.g. 'UNI-ICM9V')."
        ),
    )
    async def get_knowledge_base(knowledge_id: Optional[str] = None) -> Dict[str, Any]:
        kb_id, owner_id = _resolve_kb(knowledge_id)
        from supabase import create_client
        from config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
        db = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
        kb = db.table("knowledge_bases").select("*").eq("id", kb_id).execute().data[0]
        courses = repo.list_courses(kb_id)
        file_count = db.table("files").select("id", count="exact").eq("knowledge_base_id", kb_id).execute().count
        return {
            "knowledge_id": kb["knowledge_id"],
            "visibility": kb["visibility"],
            "course_count": len(courses),
            "file_count": file_count or 0,
            "courses": [{"course_id": c["id"], "course_code": c["course_code"], "course_name": c["course_name"]} for c in courses],
        }

    # -----------------------------------------------------------------
    # Tool 2: list_courses
    # -----------------------------------------------------------------
    @app.tool(
        name="list_courses",
        description="List all enrolled/saved academic courses. Optional knowledge_id (e.g. 'UNI-ICM9V').",
    )
    async def list_courses(knowledge_id: Optional[str] = None) -> List[Dict[str, Any]]:
        kb_id, _ = _resolve_kb(knowledge_id)
        return repo.list_courses(kb_id)

    # -----------------------------------------------------------------
    # Tool 3: list_files
    # -----------------------------------------------------------------
    @app.tool(
        name="list_files",
        description=(
            "List academic files (lecture slides, notes, assignments, question papers). "
            "Filtered by course_code (e.g. 'CSE 215'), exam_type (midterm/final/both/quiz/other), "
            "and/or category. Returns file metadata and download URLs. "
            "knowledge_id: optional student Knowledge ID (e.g. 'UNI-ICM9V')."
        ),
    )
    async def list_files(
        course_code: Optional[str] = None,
        exam_type: Optional[str] = None,
        file_category: Optional[str] = None,
        knowledge_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        kb_id, _ = _resolve_kb(knowledge_id)
        course_id = None
        if course_code:
            courses = repo.list_courses(kb_id)
            c_code_clean = course_code.replace(" ", "").upper()
            match = [c for c in courses if c["course_code"].replace(" ", "").upper() == c_code_clean]
            if match:
                course_id = match[0]["id"]
        files = repo.list_files(kb_id, course_id=course_id, exam_type=exam_type, file_category=file_category)
        return [_file_to_info(f) for f in files]

    # -----------------------------------------------------------------
    # Tool 4: get_file_metadata
    # -----------------------------------------------------------------
    @app.tool(
        name="get_file_metadata",
        description="Get metadata and a signed download URL for a specific file by file_id.",
    )
    async def get_file_metadata(file_id: str) -> Dict[str, Any]:
        f = repo.get_file_by_id(file_id)
        if not f:
            raise ValueError(f"File '{file_id}' not found.")
        if not repo.can_access_file(f, _caller["user_id"]):
            raise PermissionError("You do not have permission to access this file.")
        return _file_to_info(f)

    # -----------------------------------------------------------------
    # Tool 5: get_original_file
    # -----------------------------------------------------------------
    @app.tool(
        name="get_original_file",
        description=(
            "Retrieve an original academic file. "
            "For PDFs ≤200 KB: returns inline binary (BlobResource). "
            "For larger PDFs: returns a signed download URL + page preview URLs. "
            "For PPTX/DOCX: returns full extracted text (no chunking). "
            "Always returns file metadata and a signed download URL."
        ),
    )
    async def get_original_file(
        file_id: str,
        include_binary: bool = True,
    ) -> List[Union[types.TextContent, types.EmbeddedResource]]:
        f = repo.get_file_by_id(file_id)
        if not f:
            raise ValueError(f"File '{file_id}' not found.")
        if not repo.can_access_file(f, _caller["user_id"]):
            raise PermissionError("Access denied.")

        meta = _file_to_info(f)
        content_blocks: List[Union[types.TextContent, types.EmbeddedResource]] = []

        # --- PPTX / DOCX: full text extraction (no chunking, no RAG) ---
        if f["mime_type"] != "application/pdf":
            try:
                file_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])
                extracted = extract_text(file_bytes, f["mime_type"])
                if extracted:
                    meta["full_text"] = extracted
                    meta["delivery_method"] = "full_text_extraction"
                    meta["note"] = "Complete file text extracted. No chunking applied."
                else:
                    meta["delivery_method"] = "download_url"
                    meta["note"] = "Use download_url to access this file."
            except Exception as e:
                meta["delivery_method"] = "download_url"
                meta["extraction_error"] = str(e)
            content_blocks.append(types.TextContent(type="text", text=json.dumps(meta, indent=2, default=str)))
            return content_blocks

        # --- PDF: try inline binary first, fallback to URL ---
        if include_binary:
            try:
                pdf_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])
                if len(pdf_bytes) <= MAX_INLINE_PDF_BYTES:
                    # Small PDF — inline as BlobResource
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
                    # Large PDF — give URL + preview info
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
            "Render a specific page of a PDF file as a high-resolution PNG image. "
            "Use this for large PDFs, or when you need to visually inspect diagrams, "
            "equations, tables, or handwritten content. scale: 1.0–4.0 (default 2.0)."
        ),
    )
    async def preview_file_page(
        file_id: str,
        page_number: int = 1,
        scale: float = 2.0,
    ) -> List[Union[types.TextContent, types.ImageContent]]:
        f = repo.get_file_by_id(file_id)
        if not f:
            raise ValueError(f"File '{file_id}' not found.")
        if not repo.can_access_file(f, _caller["user_id"]):
            raise PermissionError("Access denied.")
        if f["mime_type"] != "application/pdf":
            raise ValueError("Page preview is only available for PDF files. Use get_original_file for PPTX/DOCX.")
        pdf_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])
        png_bytes, p_num, total_pages = render_pdf_page_to_png(pdf_bytes, page_number, scale)
        b64 = base64.b64encode(png_bytes).decode("ascii")
        return [
            types.TextContent(type="text", text=json.dumps({
                "file_id": file_id,
                "file_name": f["file_name"],
                "page_number": p_num,
                "total_pages": total_pages,
                "image_format": "image/png",
                "scale": scale,
            }, indent=2)),
            types.ImageContent(type="image", data=b64, mimeType="image/png"),
        ]

    # -----------------------------------------------------------------
    # Tool 7: search_files
    # -----------------------------------------------------------------
    @app.tool(
        name="search_files",
        description=(
            "Search files by keyword in file name, course, or topic. "
            "Returns matching files with metadata and download URLs. "
            "knowledge_id: optional student ID (e.g. 'UNI-ICM9V')."
        ),
    )
    async def search_files(query: str, knowledge_id: Optional[str] = None) -> List[Dict[str, Any]]:
        kb_id, _ = _resolve_kb(knowledge_id)
        all_files = repo.list_files(kb_id)
        q = query.lower()
        matched = [
            f for f in all_files
            if q in (f.get("file_name") or "").lower()
            or q in (f.get("topic") or "").lower()
            or q in (f.get("courses", {}).get("course_code") or "").lower()
            or q in (f.get("courses", {}).get("course_name") or "").lower()
        ]
        return [_file_to_info(f) for f in matched]

    return app
