"""OAuth 2.1 + PKCE Authorization Server endpoints.

Flow:
  1. AI Client (ChatGPT/Gemini) discovers /.well-known/oauth-protected-resource
  2. Client redirects user to GET /oauth/authorize?state=...&code_challenge=...
  3. User enters Knowledge ID → Bot sends Telegram Approve message
  4. User taps Approve in Telegram (bot handler updates DB)
  5. This page polls DB → redirects client with ?code=... on approval
  6. Client POSTs /oauth/token with code + verifier → gets JWT access + refresh tokens
"""
import hashlib
import base64
import secrets
import logging
import time
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Request, Form, Query, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from jose import jwt
from database import repository as repo
from config import (
    PUBLIC_BASE_URL, JWT_SECRET, JWT_ALGORITHM,
    JWT_ACCESS_TOKEN_EXPIRE, JWT_REFRESH_TOKEN_EXPIRE
)

logger = logging.getLogger("daffo.oauth")
router = APIRouter(prefix="/oauth", tags=["OAuth 2.1"])

_AUTH_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)


def _enforce_rate_limit(bucket_key: str, max_hits: int, window_sec: float = 300.0) -> None:
    now = time.monotonic()
    hits = [t for t in _AUTH_RATE_BUCKETS[bucket_key] if now - t < window_sec]
    if len(hits) >= max_hits:
        _AUTH_RATE_BUCKETS[bucket_key] = hits
        raise HTTPException(
            status_code=429,
            detail="Too many authorization attempts. Please wait a few minutes and try again.",
        )
    hits.append(now)
    _AUTH_RATE_BUCKETS[bucket_key] = hits

# ---- Discovery documents ----------------------------------------

# ChatGPT only stores/uses a refresh token when the authorization server
# advertises "offline_access" (and the client requests it). Without it,
# ChatGPT loses access once the short-lived access token expires and the
# user has to re-approve in Telegram. The token endpoint already issues
# and rotates refresh tokens (30-day DB expiry); this makes clients ask
# for one in the first place.
_SUPPORTED_SCOPES = ("read", "offline_access")


def _normalize_scopes(requested: Optional[str]) -> str:
    """Keep only supported scopes from a client request (space/comma separated).

    Falls back to "read" when nothing supported was requested. Callers that
    omit the scope entirely get the Query default ("read offline_access").
    """
    granted: list[str] = []
    for scope in (requested or "").replace(",", " ").split():
        if scope in _SUPPORTED_SCOPES and scope not in granted:
            granted.append(scope)
    return " ".join(granted) if granted else "read"


@router.get("/.well-known/oauth-protected-resource", include_in_schema=False)
async def oauth_protected_resource():
    return {
        "resource": f"{PUBLIC_BASE_URL}/mcp",
        "authorization_servers": [f"{PUBLIC_BASE_URL}"],
        "scopes_supported": list(_SUPPORTED_SCOPES),
    }


@router.get("/.well-known/oauth-authorization-server", include_in_schema=False)
async def oauth_authorization_server():
    return {
        "issuer": PUBLIC_BASE_URL,
        "authorization_endpoint": f"{PUBLIC_BASE_URL}/oauth/authorize",
        "token_endpoint": f"{PUBLIC_BASE_URL}/oauth/token",
        "token_endpoint_auth_methods_supported": ["none"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "code_challenge_methods_supported": ["S256"],
        "response_types_supported": ["code"],
        "scopes_supported": list(_SUPPORTED_SCOPES),
        "registration_endpoint": f"{PUBLIC_BASE_URL}/oauth/register",
    }


# Dynamic Client Registration (ChatGPT requirement)
@router.post("/register", include_in_schema=False)
async def dynamic_client_registration(request: Request):
    body = await request.json()
    client_id = secrets.token_urlsafe(16)
    return JSONResponse({
        "client_id": client_id,
        "client_id_issued_at": int(datetime.now(timezone.utc).timestamp()),
        "redirect_uris": body.get("redirect_uris", []),
        "grant_types": ["authorization_code", "refresh_token"],
        "token_endpoint_auth_method": "none",
        "scope": "read offline_access",
    })


# ---- Authorization endpoint (shows Approve page) ----------------

AUTHORIZE_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Daffo Buddy — Connect AI</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         background: #f0f4f8; display:flex; justify-content:center; align-items:center;
         min-height:100vh; margin:0; }}
  .card {{ background:#fff; border-radius:16px; padding:40px; max-width:400px; width:90%;
           box-shadow:0 4px 24px rgba(0,0,0,0.10); text-align:center; }}
  .logo {{ font-size:48px; margin-bottom:8px; }}
  h1 {{ font-size:22px; color:#1a202c; margin:0 0 6px; }}
  p  {{ color:#718096; font-size:14px; margin:0 0 24px; }}
  .client-badge {{ background:#EBF8FF; color:#2B6CB0; border-radius:8px;
                   padding:8px 16px; font-size:13px; font-weight:600; margin-bottom:20px; display:inline-block; }}
  input {{ width:100%; padding:12px 16px; border:2px solid #E2E8F0; border-radius:10px;
           font-size:15px; outline:none; box-sizing:border-box; margin-bottom:14px; }}
  input:focus {{ border-color:#4299E1; }}
  button {{ width:100%; padding:13px; background:#3182CE; color:#fff; border:none;
            border-radius:10px; font-size:15px; font-weight:600; cursor:pointer; }}
  button:hover {{ background:#2B6CB0; }}
  .steps {{ text-align:left; background:#F7FAFC; border-radius:10px;
            padding:14px 18px; margin-bottom:20px; font-size:13px; color:#4A5568; }}
  .steps li {{ margin-bottom:5px; }}
</style>
</head>
<body>
<div class="card">
  <div class="logo">🤖</div>
  <h1>Daffo Buddy</h1>
  <p>Connect your AI assistant to your academic files</p>
  <div class="client-badge">🔗 Connecting: {client_name}</div>
  <div class="steps">
    <ol>
      <li>Enter your <strong>Knowledge ID</strong> below</li>
      <li>Check Telegram for a confirmation message</li>
      <li>Tap <strong>✅ Allow Access</strong> in Telegram</li>
    </ol>
  </div>
  <form method="POST" action="/oauth/authorize">
    <input type="hidden" name="state" value="{state}">
    <input type="text" name="knowledge_id" placeholder="Your Knowledge ID (e.g. UNI-A8F21)"
           autocomplete="off" autocapitalize="characters" required>
    <button type="submit">Send Telegram Approval →</button>
  </form>
</div>
</body>
</html>
"""

WAITING_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Daffo Buddy — Waiting for Approval</title>
<style>
  body {{ font-family:-apple-system,sans-serif; background:#f0f4f8;
         display:flex; justify-content:center; align-items:center; min-height:100vh; }}
  .card {{ background:#fff; border-radius:16px; padding:40px; max-width:400px; width:90%;
           text-align:center; box-shadow:0 4px 24px rgba(0,0,0,0.10); }}
  .spinner {{ font-size:48px; animation:spin 2s linear infinite; display:inline-block; }}
  @keyframes spin {{ from{{transform:rotate(0deg)}} to{{transform:rotate(360deg)}} }}
  h2 {{ color:#1a202c; }}
  p {{ color:#718096; font-size:14px; }}
  .status-text {{ color:#3182ce; font-weight:600; margin-top:12px; font-size:15px; }}
</style>
</head>
<body>
<div class="card">
  <div class="spinner">📱</div>
  <h2>Waiting for your approval...</h2>
  <p>Open <strong>Telegram</strong> and tap <strong>✅ Allow Access</strong><br>
  in the message from Daffo Buddy Bot.</p>
  <div class="status-text" id="status-label">Checking authorization...</div>
</div>
<script>
const state = "{state}";
async function poll() {{
  try {{
    const res = await fetch("/oauth/authorize/status?state=" + encodeURIComponent(state));
    const data = await res.json();
    if (data.status === "approved" && data.redirect) {{
      document.getElementById("status-label").innerText = "✅ Approved! Redirecting back to AI...";
      window.location.href = data.redirect;
      return;
    }} else if (data.status === "denied") {{
      document.getElementById("status-label").innerText = "❌ Access was denied.";
      document.getElementById("status-label").style.color = "red";
      return;
    }}
  }} catch (err) {{
    console.error(err);
  }}
  setTimeout(poll, 1500);
}}
poll();
</script>
</body>
</html>
"""


@router.get("/authorize")
async def authorize_get(
    request: Request,
    state: str = Query(...),
    code_challenge: str = Query(...),
    code_challenge_method: str = Query("S256"),
    client_id: str = Query("unknown"),
    redirect_uri: str = Query(...),
    scope: str = Query("read offline_access"),
    response_type: str = Query("code"),
):
    if code_challenge_method != "S256":
        raise HTTPException(status_code=400, detail="Only S256 PKCE is supported.")
    repo.create_oauth_session(
        state=state,
        code_challenge=code_challenge,
        client_id=client_id,
        redirect_uri=redirect_uri,
        scope=_normalize_scopes(scope),
    )
    client_name = client_id.replace("_", " ").title()
    return HTMLResponse(AUTHORIZE_PAGE.format(state=state, client_name=client_name))


@router.post("/authorize")
async def authorize_post(
    request: Request,
    state: str = Form(...),
    knowledge_id: str = Form(...),
):
    """User submitted the Knowledge ID form → find them → send Telegram approval."""
    from server.services.telegram import send_oauth_approval_to_user

    client_ip = request.client.host if request.client else "unknown"
    _enforce_rate_limit(f"ip:{client_ip}", max_hits=15, window_sec=300.0)

    session = repo.get_oauth_session(state)
    if not session or session["status"] != "pending":
        raise HTTPException(status_code=400, detail="Invalid or expired authorization request.")

    kid = knowledge_id.strip().upper()
    _enforce_rate_limit(f"kid:{kid}", max_hits=5, window_sec=300.0)

    kb = repo.get_knowledge_base_by_kid(kid)
    if not kb:
        return HTMLResponse(
            AUTHORIZE_PAGE.format(state=state, client_name=session["client_id"]).replace(
                "</form>", "<p style='color:red'>❌ Knowledge ID not found. Please check and try again.</p></form>"
            )
        )

    # Notify Telegram user (pass 36-char session UUID so Telegram callback_data stays under 64 bytes)
    await send_oauth_approval_to_user(
        user_id_in_db=kb["owner_id"],
        session_id=session["id"],
        client_id=session["client_id"],
    )
    # Store knowledge_id in session for polling
    repo._supabase().table("oauth_sessions").update({
        "knowledge_id": kb["knowledge_id"],
    }).eq("state", state).execute()

    return HTMLResponse(WAITING_PAGE.format(state=state))


@router.get("/authorize/status")
async def authorize_status(state: str = Query(...)):
    """Polled by /authorize waiting page — returns redirect URL when approved."""
    session = repo.get_oauth_session(state)
    if not session:
        return JSONResponse({"status": "not_found"})
    if session["status"] == "approved" and session.get("code"):
        redirect = f"{session['redirect_uri']}?code={session['code']}&state={state}"
        return JSONResponse({"status": "approved", "redirect": redirect})
    return JSONResponse({"status": session["status"]})


# ---- Token endpoint ---------------------------------------------

def _make_access_token(user_id: str, kb_id: str, scope: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "kb_id": kb_id,
        "scope": scope,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=JWT_ACCESS_TOKEN_EXPIRE)).timestamp()),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _verify_pkce(code_verifier: str, code_challenge: str) -> bool:
    digest = hashlib.sha256(code_verifier.encode()).digest()
    computed = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    return computed == code_challenge


@router.post("/token")
async def token_endpoint(
    grant_type: str = Form(...),
    code: Optional[str] = Form(None),
    code_verifier: Optional[str] = Form(None),
    redirect_uri: Optional[str] = Form(None),
    refresh_token: Optional[str] = Form(None),
    client_id: str = Form("unknown"),
):
    if grant_type == "authorization_code":
        if not code or not code_verifier:
            raise HTTPException(status_code=400, detail="code and code_verifier required.")
        session = repo.use_oauth_code(code)
        if not session:
            raise HTTPException(status_code=400, detail="Invalid or already used authorization code.")
        if not _verify_pkce(code_verifier, session["code_challenge"]):
            raise HTTPException(status_code=400, detail="PKCE verification failed.")
        kb = repo.get_knowledge_base_by_kid(session["knowledge_id"])
        user_id = kb["owner_id"]
        kb_id = kb["id"]
        scope = session["scope"]

    elif grant_type == "refresh_token":
        if not refresh_token:
            raise HTTPException(status_code=400, detail="refresh_token required.")
        record = repo.validate_refresh_token(refresh_token)
        if not record:
            raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")
        user_id = record["user_id"]
        kb_id = record["knowledge_base_id"]
        scope = record["scope"]
        # BUG FIX: rotation issued a new refresh token but left the old one
        # valid for 30 days (replayable). Revoke the consumed token now.
        repo.revoke_refresh_token(record["id"])

    else:
        raise HTTPException(status_code=400, detail=f"Unsupported grant_type: {grant_type}")

    access_token = _make_access_token(user_id, kb_id, scope)
    new_refresh = secrets.token_urlsafe(48)
    repo.save_refresh_token(user_id, kb_id, client_id, scope, new_refresh)

    return {
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": JWT_ACCESS_TOKEN_EXPIRE,
        "refresh_token": new_refresh,
        "scope": scope,
    }
