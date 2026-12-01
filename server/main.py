"""FastAPI app — MCP + OAuth + REST API + Signed File Proxy."""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import logging
from typing import Optional
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse
from mcp.server.transport_security import TransportSecuritySettings

from config import APP_NAME, APP_VERSION, APP_DESCRIPTION, LOG_LEVEL, PUBLIC_BASE_URL
from server.oauth.provider import router as oauth_router
from server.oauth.middleware import get_caller_from_request
from server.mcp.tools import create_mcp_server, _file_to_info
from server.services.signed_url import verify_signed_url
from server.services.telegram import stream_telegram_file, fetch_telegram_file_bytes
from server.services.file_preview import render_pdf_page_to_png
from server.services.text_extract import extract_text
from database import repository as repo

logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO))
logger = logging.getLogger("daffo.server")

mcp_app = create_mcp_server()


@asynccontextmanager
async def lifespan(app: FastAPI):
    import asyncio
    from bot.main import start_bot_polling, stop_bot_polling, setup_bot_webhook

    logger.info(f"Starting {APP_NAME} v{APP_VERSION}...")
    bot_task = None

    async def _register_webhook():
        try:
            await setup_bot_webhook()
        except Exception as e:
            logger.error(f"Failed to register Telegram webhook: {e}")

    if PUBLIC_BASE_URL.startswith("https://"):
        # Production: register Telegram Webhook in background so Uvicorn binds $PORT immediately
        bot_task = asyncio.create_task(_register_webhook())
    else:
        # Local dev: use polling in background asyncio task
        bot_task = asyncio.create_task(start_bot_polling())

    try:
        async with mcp_app.session_manager.run():
            yield
    finally:
        await stop_bot_polling()
        if bot_task:
            bot_task.cancel()
        logger.info("Server shutting down.")


def create_app() -> FastAPI:
    app = FastAPI(
        title=APP_NAME,
        version=APP_VERSION,
        description=APP_DESCRIPTION,
        lifespan=lifespan,
        servers=[
            {"url": "https://daffo-buddy.onrender.com", "description": "Production Server"},
        ],
    )

    # CORS — allow ChatGPT/Gemini origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Mcp-Session-Id", "MCP-Protocol-Version"],
        max_age=86400,
    )

    # OAuth discovery docs at root level (required by ChatGPT & Gemini)
    app.include_router(oauth_router)

    # Also expose well-known at root (some clients look here directly)
    @app.get("/.well-known/oauth-protected-resource", include_in_schema=False)
    async def wk_resource():
        return RedirectResponse("/oauth/.well-known/oauth-protected-resource")

    @app.get("/.well-known/oauth-authorization-server", include_in_schema=False)
    async def wk_as():
        return RedirectResponse("/oauth/.well-known/oauth-authorization-server")

    # -----------------------------------------------------------------
    # Health
    # -----------------------------------------------------------------
    @app.get("/", tags=["Health"])
    @app.head("/", tags=["Health"])
    async def root():
        return {
            "status": "online",
            "service": APP_NAME,
            "version": APP_VERSION,
            "mcp_url": "/mcp",
            "docs_url": "/docs",
            "connect_guide": "Use /connect in Telegram to get started.",
        }

    @app.get("/health", tags=["Health"])
    async def health():
        return {"status": "healthy", "service": APP_NAME, "version": APP_VERSION}

    @app.post("/telegram/webhook", include_in_schema=False)
    async def telegram_webhook(request: Request):
        from bot.main import get_webhook_secret, process_telegram_update

        secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        if secret != get_webhook_secret():
            raise HTTPException(status_code=403, detail="Invalid webhook secret.")
        payload = await request.json()
        await process_telegram_update(payload)
        return {"ok": True}

    # -----------------------------------------------------------------
    # Signed File Proxy (Telegram → Client, no Bot Token exposure)
    # -----------------------------------------------------------------
    @app.get("/api/files/{file_id}/download", tags=["Files"])
    async def download_file(file_id: str, exp: int = Query(...), sig: str = Query(...)):
        if not verify_signed_url(file_id, exp, sig):
            raise HTTPException(status_code=403, detail="Invalid or expired download link.")
        f = repo.get_file_by_id(file_id)
        if not f:
            raise HTTPException(status_code=404, detail="File not found.")
        return StreamingResponse(
            stream_telegram_file(f["telegram_file_id"]),
            media_type=f["mime_type"],
            headers={"Content-Disposition": f'attachment; filename="{f["file_name"]}"'},
        )

    @app.get("/api/files/{file_id}/pages/{page_number}", tags=["Files"])
    async def preview_page(
        file_id: str, page_number: int,
        exp: int = Query(...), sig: str = Query(...),
        scale: float = Query(2.0, ge=0.5, le=4.0),
    ):
        if not verify_signed_url(file_id, exp, sig):
            raise HTTPException(status_code=403, detail="Invalid or expired preview link.")
        f = repo.get_file_by_id(file_id)
        if not f:
            raise HTTPException(status_code=404, detail="File not found.")
        file_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])

        if f["mime_type"] == "application/pdf":
            png_bytes, p_num, total = render_pdf_page_to_png(file_bytes, page_number, scale)
            media_type = "image/png"
        elif "presentation" in f["mime_type"] or f["mime_type"] == "application/vnd.ms-powerpoint":
            from pptx import Presentation
            import io
            prs = Presentation(io.BytesIO(file_bytes))
            total = len(prs.slides)
            if page_number < 1 or page_number > total:
                raise HTTPException(status_code=400, detail=f"Slide out of range (1-{total})")
            slide = prs.slides[page_number - 1]
            png_bytes = None
            media_type = "image/png"
            for shape in slide.shapes:
                if hasattr(shape, "image"):
                    png_bytes = shape.image.blob
                    media_type = shape.image.content_type or "image/png"
                    break
            if not png_bytes:
                raise HTTPException(status_code=404, detail="No image found on this slide.")
            p_num = page_number
        else:
            raise HTTPException(status_code=400, detail="Preview only supported for PDF and PPTX files.")

        return Response(content=png_bytes, media_type=media_type, headers={
            "X-Total-Pages": str(total), "X-Current-Page": str(p_num),
            "Cache-Control": "public, max-age=120",
        })

    # -----------------------------------------------------------------
    # REST API for ChatGPT Custom GPT Actions & External Clients
    # -----------------------------------------------------------------
    def resolve_request_kb(request: Request, knowledge_id: Optional[str] = None) -> tuple[str, str | None]:
        caller = get_caller_from_request(request)
        if caller and caller.get("kb_id"):
            return caller["kb_id"], caller.get("sub")
        if knowledge_id:
            kb = repo.get_knowledge_base_by_kid(knowledge_id.strip().upper())
            if kb:
                return kb["id"], kb.get("owner_id")
            raise HTTPException(status_code=404, detail=f"Knowledge ID '{knowledge_id}' not found.")
        # Single-user fallback: if only 1 user exists in DB, use their knowledge base automatically
        from supabase import create_client
        from config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
        db = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
        all_kbs = db.table("knowledge_bases").select("*").order("created_at", desc=True).limit(2).execute().data
        if len(all_kbs) == 1:
            return all_kbs[0]["id"], all_kbs[0].get("owner_id")
        raise HTTPException(
            status_code=400,
            detail="Please provide your Knowledge ID (e.g. UNI-ICM9V) or connect via /connect in Telegram.",
        )

    @app.get(
        "/api/knowledge-base",
        tags=["Academic Materials"],
        summary="Get Knowledge Base Summary and Courses",
        operation_id="get_knowledge_base",
    )
    async def get_knowledge_base_api(
        request: Request,
        knowledge_id: Optional[str] = Query(None, description="Optional student Knowledge ID (e.g. UNI-ICM9V)"),
    ):
        """Returns Knowledge Base info, enrolled courses, and total file count for a student."""
        kb_id, owner_id = resolve_request_kb(request, knowledge_id)
        from supabase import create_client
        from config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
        db = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
        kbs = db.table("knowledge_bases").select("*").eq("id", kb_id).execute().data
        if not kbs:
            raise HTTPException(status_code=404, detail="Knowledge base not found.")
        kb = kbs[0]
        courses = repo.list_courses(kb_id)
        file_count = db.table("files").select("id", count="exact").eq("knowledge_base_id", kb_id).execute().count or 0
        return {
            "knowledge_id": kb["knowledge_id"],
            "visibility": kb["visibility"],
            "course_count": len(courses),
            "file_count": file_count,
            "courses": [
                {"course_id": c["id"], "course_code": c["course_code"], "course_name": c["course_name"]}
                for c in courses
            ],
        }

    @app.get(
        "/api/courses",
        tags=["Academic Materials"],
        summary="List All Courses",
        operation_id="list_courses",
    )
    async def list_courses_api(
        request: Request,
        knowledge_id: Optional[str] = Query(None, description="Optional student Knowledge ID (e.g. UNI-ICM9V)"),
    ):
        """List all courses enrolled or saved in the student's knowledge base."""
        kb_id, _ = resolve_request_kb(request, knowledge_id)
        courses = repo.list_courses(kb_id)
        return courses

    @app.get(
        "/api/files",
        tags=["Academic Materials"],
        summary="List or Filter Academic Files",
        operation_id="list_files",
    )
    async def list_files_api(
        request: Request,
        course_code: Optional[str] = Query(None, description="Filter by course code (e.g. CSE 215, CSE215)"),
        exam_type: Optional[str] = Query(None, description="Filter by exam type (midterm, final, quiz, other)"),
        file_category: Optional[str] = Query(None, description="Filter by category (slide, note, question, assignment, solution, book)"),
        knowledge_id: Optional[str] = Query(None, description="Optional student Knowledge ID (e.g. UNI-ICM9V)"),
    ):
        """List academic files (lecture slides, notes, assignments, question papers). Returns file metadata and download URLs."""
        kb_id, _ = resolve_request_kb(request, knowledge_id)
        course_id = None
        if course_code:
            courses = repo.list_courses(kb_id)
            c_code_clean = course_code.replace(" ", "").upper()
            match = [c for c in courses if c["course_code"].replace(" ", "").upper() == c_code_clean]
            if match:
                course_id = match[0]["id"]
            else:
                match_loose = [
                    c for c in courses
                    if c_code_clean in c["course_code"].replace(" ", "").upper()
                    or c_code_clean in c.get("course_name", "").upper()
                ]
                if match_loose:
                    course_id = match_loose[0]["id"]

        files = repo.list_files(kb_id, course_id=course_id, exam_type=exam_type, file_category=file_category)
        return [_file_to_info(f) for f in files]

    @app.get(
        "/api/search",
        tags=["Academic Materials"],
        summary="Search Academic Files",
        operation_id="search_files",
    )
    async def search_files_api(
        request: Request,
        query: str = Query(..., description="Search keyword in file name, topic, or course name"),
        knowledge_id: Optional[str] = Query(None, description="Optional student Knowledge ID (e.g. UNI-ICM9V)"),
    ):
        """Search academic files by keyword in file name, course code, course name, or topic."""
        kb_id, _ = resolve_request_kb(request, knowledge_id)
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

    @app.get(
        "/api/files/{file_id}",
        tags=["Academic Materials"],
        summary="Get File Details",
        operation_id="get_file_info",
    )
    async def get_file_info_api(request: Request, file_id: str):
        """Get metadata and a signed download URL for a specific file by file_id."""
        caller = get_caller_from_request(request)
        caller_user_id = caller.get("sub") if caller else None
        f = repo.get_file_by_id(file_id)
        if not f:
            raise HTTPException(status_code=404, detail="File not found.")
        if caller_user_id and not repo.can_access_file(f, caller_user_id):
            raise HTTPException(status_code=403, detail="Permission denied.")
        return _file_to_info(f)

    @app.get(
        "/api/files/{file_id}/content",
        tags=["Academic Materials"],
        summary="Get File Extracted Content",
        operation_id="get_file_content",
    )
    async def get_file_content_api(request: Request, file_id: str):
        """Extract text from PPTX slides or DOCX notes so ChatGPT can read them directly."""
        caller = get_caller_from_request(request)
        caller_user_id = caller.get("sub") if caller else None
        f = repo.get_file_by_id(file_id)
        if not f:
            raise HTTPException(status_code=404, detail="File not found.")
        if caller_user_id and not repo.can_access_file(f, caller_user_id):
            raise HTTPException(status_code=403, detail="Permission denied.")

        info = _file_to_info(f)
        if f["mime_type"] != "application/pdf":
            try:
                file_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])
                extracted = extract_text(file_bytes, f["mime_type"])
                if extracted:
                    info["full_text"] = extracted
                    info["delivery_method"] = "full_text_extraction"
                else:
                    if "presentation" in f["mime_type"] or f["mime_type"] == "application/vnd.ms-powerpoint":
                        from pptx import Presentation
                        import io
                        prs = Presentation(io.BytesIO(file_bytes))
                        total_slides = len(prs.slides)
                        info["delivery_method"] = "slide_images"
                        info["total_slides"] = total_slides
                        info["note"] = (
                            f"This PPTX presentation has {total_slides} slide images. "
                            f"Use the preview page endpoint or 'preview_file_page' tool with page_number (1 to {total_slides}) "
                            "to view each slide image directly and explain its contents."
                        )
                    else:
                        info["delivery_method"] = "download_url"
            except Exception as e:
                info["extraction_error"] = str(e)
        else:
            info["delivery_method"] = "pdf_preview_available"
            info["note"] = "For PDF, use the download_url or preview page endpoint."
        return info

    class MCPPathMiddleware:
        def __init__(self, app):
            self.app = app

        async def __call__(self, scope, receive, send):
            if scope.get("type") != "http":
                await self.app(scope, receive, send)
                return

            path = scope.get("path", "")
            method = scope.get("method", "GET")

            if path in ("/mcp", "/sse"):
                if method == "HEAD":
                    await Response(status_code=status.HTTP_200_OK)(scope, receive, send)
                    return

                if path == "/mcp" and method == "GET":
                    header_names = {k.lower() for k, _ in scope.get("headers", [])}
                    is_mcp_client = (
                        b"mcp-protocol-version" in header_names
                        or b"mcp-session-id" in header_names
                    )
                    if not is_mcp_client:
                        query = scope.get("query_string", b"").decode("latin-1")
                        target = "/sse/" + (f"?{query}" if query else "")
                        await RedirectResponse(
                            url=target, status_code=status.HTTP_307_TEMPORARY_REDIRECT
                        )(scope, receive, send)
                        return

                scope = dict(scope)
                scope["path"] = path + "/"
                scope["raw_path"] = scope["path"].encode("latin-1")
                await self.app(scope, receive, send)
                return

            if path == "/sse/messages":
                scope = dict(scope)
                scope["path"] = "/sse/messages/"
                scope["raw_path"] = b"/sse/messages/"
                await self.app(scope, receive, send)
                return

            await self.app(scope, receive, send)

    app.add_middleware(MCPPathMiddleware)

    # -----------------------------------------------------------------
    # MCP — Auth middleware: inject caller into MCP context
    # -----------------------------------------------------------------
    class MCPAuthMiddleware:
        def __init__(self, app):
            self.app = app

        async def __call__(self, scope, receive, send):
            if scope.get("type") == "http":
                request = Request(scope, receive)
                caller = get_caller_from_request(request)
                if caller:
                    mcp_app._set_caller(caller.get("sub"), caller.get("kb_id"))
                else:
                    mcp_app._set_caller(None, None)
            await self.app(scope, receive, send)

    app.add_middleware(MCPAuthMiddleware)

    # Mount MCP transports
    transport_security = TransportSecuritySettings(enable_dns_rebinding_protection=False)

    try:
        streamable = mcp_app.streamable_http_app(
            streamable_http_path="/",
            json_response=False,
            stateless_http=True,
            transport_security=transport_security,
            host="0.0.0.0",
        )
        app.mount("/mcp", streamable)
        logger.info("Mounted Streamable HTTP MCP at /mcp (Gemini + modern ChatGPT)")
    except Exception as e:
        logger.warning(f"Streamable HTTP MCP failed: {e}")

    try:
        sse = mcp_app.sse_app(sse_path="/", message_path="/messages/",
                               transport_security=transport_security, host="0.0.0.0")
        app.mount("/sse", sse)
        logger.info("Mounted SSE MCP at /sse (legacy ChatGPT custom plugin)")
    except Exception as e:
        logger.warning(f"SSE MCP failed: {e}")

    return app


app = create_app()
