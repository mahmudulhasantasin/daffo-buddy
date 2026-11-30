"""FastAPI app — MCP + OAuth + REST API + Signed File Proxy."""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse
from mcp.server.transport_security import TransportSecuritySettings

from config import APP_NAME, APP_VERSION, APP_DESCRIPTION, LOG_LEVEL
from server.oauth.provider import router as oauth_router
from server.oauth.middleware import get_caller_from_request
from server.mcp.tools import create_mcp_server
from server.services.signed_url import verify_signed_url
from server.services.telegram import stream_telegram_file, fetch_telegram_file_bytes
from server.services.file_preview import render_pdf_page_to_png
from database import repository as repo

logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO))
logger = logging.getLogger("daffo.server")

mcp_app = create_mcp_server()


@asynccontextmanager
async def lifespan(app: FastAPI):
    import asyncio
    from bot.main import start_bot_polling, stop_bot_polling

    logger.info(f"Starting {APP_NAME} v{APP_VERSION}...")
    # Start Telegram Bot in background asyncio task
    bot_task = asyncio.create_task(start_bot_polling())

    try:
        async with mcp_app.session_manager.run():
            yield
    finally:
        await stop_bot_polling()
        bot_task.cancel()
        logger.info("Server shutting down.")


def create_app() -> FastAPI:
    app = FastAPI(
        title=APP_NAME,
        version=APP_VERSION,
        description=APP_DESCRIPTION,
        lifespan=lifespan,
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
        if not f or f["mime_type"] != "application/pdf":
            raise HTTPException(status_code=404, detail="PDF file not found.")
        pdf_bytes = await fetch_telegram_file_bytes(f["telegram_file_id"])
        png_bytes, p_num, total = render_pdf_page_to_png(pdf_bytes, page_number, scale)
        return Response(content=png_bytes, media_type="image/png", headers={
            "X-Total-Pages": str(total), "X-Current-Page": str(p_num),
            "Cache-Control": "public, max-age=120",
        })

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

    app.add_middleware(MCPAuthMiddleware)

    return app


app = create_app()
