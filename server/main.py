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
from server.mcp.tools import create_mcp_server
from server.services.access import resolve_accessible_kb, get_accessible_file
from server.services.file_service import (
    PPTX_MIME,
    file_to_info,
    filter_kb_files,
    list_screenshot_files,
    resolve_screenshot,
    screenshot_expired,
    search_kb_files,
    inspect_non_pdf_content,
)
from server.services.signed_url import verify_signed_url
from server.services.telegram import stream_telegram_file, fetch_telegram_file_bytes
from server.services.file_preview import render_pdf_page_to_png
from server.services.text_extract import extract_pptx_slide_images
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
            {"url": PUBLIC_BASE_URL, "description": "Daffo Buddy Server"},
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
        if not f or screenshot_expired(f):
            raise HTTPException(status_code=404, detail="File not found or screenshot expired.")
        # BUG FIX: a quote/newline in a user filename would corrupt the header.
        safe_name = str(f["file_name"]).replace('"', "_").replace("\n", "_").replace("\r", "_")
        return StreamingResponse(
            stream_telegram_file(f["telegram_file_id"]),
            media_type=f["mime_type"],
            headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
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
        if not f or screenshot_expired(f):
            raise HTTPException(status_code=404, detail="File not found or screenshot expired.")
        file_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])

        if f["mime_type"] == "application/pdf":
            try:
                png_bytes, p_num, total = render_pdf_page_to_png(file_bytes, page_number, scale)
            except ValueError as e:  # BUG FIX: invalid page was an uncaught 500
                raise HTTPException(status_code=400, detail=str(e))
            media_type = "image/png"
        elif f["mime_type"] == PPTX_MIME:
            try:
                images, _, total = extract_pptx_slide_images(file_bytes, page_number)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
            if not images:
                raise HTTPException(status_code=404, detail="No embedded image found on this slide.")
            png_bytes, media_type = images[0]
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
    def resolve_request_kb(request: Request, knowledge_id: Optional[str] = None) -> dict:
        caller = get_caller_from_request(request)
        caller_user_id = caller.get("sub") if caller else None
        caller_kb_id = caller.get("kb_id") if caller else None
        try:
            return resolve_accessible_kb(caller_user_id, caller_kb_id, knowledge_id)
        except LookupError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except PermissionError as e:
            status_code = 401 if caller is None and not knowledge_id else 403
            raise HTTPException(status_code=status_code, detail=str(e))

    def resolve_request_file(request: Request, file_id: str) -> dict:
        caller = get_caller_from_request(request)
        caller_user_id = caller.get("sub") if caller else None
        try:
            return get_accessible_file(file_id, caller_user_id)
        except LookupError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except PermissionError as e:
            status_code = 401 if caller is None else 403
            raise HTTPException(status_code=status_code, detail=str(e))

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
        kb = resolve_request_kb(request, knowledge_id)
        courses = repo.list_courses(kb["id"])
        file_count = repo.count_files_in_kb(kb["id"])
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
        kb = resolve_request_kb(request, knowledge_id)
        return repo.list_courses(kb["id"])

    @app.get(
        "/api/files",
        tags=["Academic Materials"],
        summary="List or Filter Academic Files",
        operation_id="list_files",
    )
    async def list_files_api(
        request: Request,
        course_code: Optional[str] = Query(None, description="Filter by course code (e.g. CSE 215, CSE215)"),
        exam_type: Optional[str] = Query(None, description="Filter by exam type (midterm, final, both, quiz, other)"),
        file_category: Optional[str] = Query(
            None,
            description="Filter by category (lecture_slide, class_note, previous_question, assignment, lab_report, book_reference, other)",
        ),
        knowledge_id: Optional[str] = Query(None, description="Optional student Knowledge ID (e.g. UNI-ICM9V)"),
    ):
        """List academic files (lecture slides, notes, assignments, question papers). Returns file metadata and download URLs."""
        kb = resolve_request_kb(request, knowledge_id)
        return filter_kb_files(kb["id"], course_code, exam_type, file_category)

    @app.get(
        "/api/search",
        tags=["Academic Materials"],
        summary="Search Academic Files",
        operation_id="search_files",
    )
    async def search_files_api(
        request: Request,
        query: str = Query(..., description="Search keyword in file name, topic, category, exam type, or course name"),
        knowledge_id: Optional[str] = Query(None, description="Optional student Knowledge ID (e.g. UNI-ICM9V)"),
    ):
        """Search academic files by keyword in file name, course code, course name, or topic."""
        kb = resolve_request_kb(request, knowledge_id)
        return search_kb_files(kb["id"], query)

    @app.get(
        "/api/screenshots",
        tags=["Academic Materials"],
        summary="List Temporary Screenshots",
        operation_id="list_screenshots",
    )
    async def list_screenshots_api(
        request: Request,
        include_expired: bool = Query(False, description="Include expired screenshots"),
        knowledge_id: Optional[str] = Query(None, description="Optional student Knowledge ID (e.g. UNI-ICM9V)"),
    ):
        """List temporary screenshots (each with its SHOT-XXXX ID and expiry), newest first."""
        kb = resolve_request_kb(request, knowledge_id)
        return [file_to_info(row) for row, _p in list_screenshot_files(kb["id"], include_expired=include_expired)]

    @app.get(
        "/api/screenshots/{code}",
        tags=["Academic Materials"],
        summary="Get Temporary Screenshot by ID",
        operation_id="get_screenshot",
    )
    async def get_screenshot_api(request: Request, code: str):
        """Resolve a temporary screenshot by code (e.g. SHOT-A3K9 or A3K9); latest when code='latest'."""
        kb = resolve_request_kb(request, None)
        use_code = None if code.strip().lower() == "latest" else code
        row, parsed, shot_status = resolve_screenshot(kb["id"], use_code)
        if shot_status == "expired" and parsed:
            raise HTTPException(status_code=404, detail=f"Screenshot {parsed['screenshot_id']} expired at {parsed['expires_at']}.")
        if row is None:
            raise HTTPException(status_code=404, detail="No active temporary screenshot found.")
        info = file_to_info(row)
        info["screenshot_status"] = shot_status
        return info

    @app.get(
        "/api/files/{file_id}",
        tags=["Academic Materials"],
        summary="Get File Details",
        operation_id="get_file_info",
    )
    async def get_file_info_api(request: Request, file_id: str):
        """Get metadata and a signed download URL for a specific file by file_id."""
        f = resolve_request_file(request, file_id)
        return file_to_info(f)

    @app.get(
        "/api/files/{file_id}/content",
        tags=["Academic Materials"],
        summary="Get File Extracted Content",
        operation_id="get_file_content",
    )
    async def get_file_content_api(request: Request, file_id: str):
        """Extract text from PPTX slides or DOCX notes so AI assistants can read them directly."""
        f = resolve_request_file(request, file_id)
        info = file_to_info(f)
        if f["mime_type"] != "application/pdf":
            try:
                await inspect_non_pdf_content(f, info)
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
            token = None
            if scope.get("type") == "http":
                request = Request(scope, receive)
                try:
                    caller = get_caller_from_request(request)
                except HTTPException as exc:
                    resp = JSONResponse(
                        {"detail": exc.detail},
                        status_code=exc.status_code,
                        headers=exc.headers,
                    )
                    await resp(scope, receive, send)
                    return
                if caller:
                    token = mcp_app._set_caller(caller.get("sub"), caller.get("kb_id"))
                else:
                    token = mcp_app._set_caller(None, None)
            try:
                await self.app(scope, receive, send)
            finally:
                if token is not None:
                    mcp_app._reset_caller(token)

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
