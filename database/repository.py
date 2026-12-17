"""Supabase repository — all DB interactions in one place."""
from __future__ import annotations
import hashlib
import secrets
import string
from datetime import datetime, timezone, timedelta
from typing import Optional
from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY


_supabase_client: Client | None = None


def _supabase() -> Client:
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    return _supabase_client


# ---- Knowledge ID generator (UNI-XXXXX) -------------------------
_CHARS = string.ascii_uppercase + string.digits

def _generate_knowledge_id() -> str:
    suffix = "".join(secrets.choice(_CHARS) for _ in range(5))
    return f"UNI-{suffix}"


# ---- Users ------------------------------------------------------

# In-memory cache: telegram_id -> (user_dict, kb_dict)
_USER_KB_CACHE: dict[int, tuple[dict, dict]] = {}


def _sync_user_profile(row: dict, username: str | None, full_name: str | None) -> dict:
    """BUG FIX: keep username/full_name in sync when a Telegram user renames.

    Previously the first-seen username was cached forever (in RAM and DB), so
    /share @new_name stopped finding the user after a rename. A None username
    (user has no public username) never overwrites a stored one.
    """
    updates: dict = {}
    if username is not None and username != row.get("username"):
        updates["username"] = username
    if full_name is not None and full_name != row.get("full_name"):
        updates["full_name"] = full_name
    if not updates:
        return row
    try:
        _supabase().table("users").update(updates).eq("id", row["id"]).execute()
    except Exception:
        pass  # best-effort: still reflect the change in the in-memory cache
    row.update(updates)
    return row


def get_or_create_user_and_kb(telegram_id: int, username: str | None, full_name: str | None) -> tuple[dict, dict]:
    """Single-query + cached lookup/creation of user and their Knowledge Base."""
    cached = _USER_KB_CACHE.get(telegram_id)
    if cached is not None:
        user_row, kb_row = cached
        _sync_user_profile(user_row, username, full_name)
        return cached

    db = _supabase()
    res = db.table("users").select("*, knowledge_bases(*)").eq("telegram_id", telegram_id).execute()
    if res.data:
        row = res.data[0]
        kbs = row.pop("knowledge_bases", []) or []
        kb = kbs[0] if kbs else _ensure_knowledge_base(row["id"])
        _sync_user_profile(row, username, full_name)
        _USER_KB_CACHE[telegram_id] = (row, kb)
        return row, kb

    new_user = db.table("users").insert({
        "telegram_id": telegram_id,
        "username": username,
        "full_name": full_name,
    }).execute().data[0]
    kb = _ensure_knowledge_base(new_user["id"])
    _USER_KB_CACHE[telegram_id] = (new_user, kb)
    return new_user, kb


def get_or_create_user(telegram_id: int, username: str | None, full_name: str | None) -> dict:
    user, _ = get_or_create_user_and_kb(telegram_id, username, full_name)
    return user


def _ensure_knowledge_base(user_id: str) -> dict:
    db = _supabase()
    result = db.table("knowledge_bases").select("*").eq("owner_id", user_id).execute()
    if result.data:
        return result.data[0]
    # Generate a unique Knowledge ID
    while True:
        kid = _generate_knowledge_id()
        exists = db.table("knowledge_bases").select("id").eq("knowledge_id", kid).execute()
        if not exists.data:
            break
    return db.table("knowledge_bases").insert({
        "owner_id": user_id,
        "knowledge_id": kid,
        "visibility": "private",
    }).execute().data[0]


def get_knowledge_base_by_telegram_id(telegram_id: int) -> dict | None:
    cached = _USER_KB_CACHE.get(telegram_id)
    if cached is not None:
        return cached[1]
    db = _supabase()
    res = db.table("users").select("*, knowledge_bases(*)").eq("telegram_id", telegram_id).execute()
    if not res.data:
        return None
    row = res.data[0]
    kbs = row.pop("knowledge_bases", []) or []
    kb = kbs[0] if kbs else _ensure_knowledge_base(row["id"])
    _USER_KB_CACHE[telegram_id] = (row, kb)
    return kb


def get_knowledge_base_by_kid(knowledge_id: str) -> dict | None:
    db = _supabase()
    result = db.table("knowledge_bases").select("*").eq("knowledge_id", knowledge_id).execute()
    return result.data[0] if result.data else None


def get_user_by_telegram_id(telegram_id: int) -> dict | None:
    db = _supabase()
    result = db.table("users").select("*").eq("telegram_id", telegram_id).execute()
    return result.data[0] if result.data else None


def get_user_by_username(username: str) -> dict | None:
    clean = username.lstrip("@").strip()
    if not clean:
        return None
    db = _supabase()
    result = db.table("users").select("*").ilike("username", clean).execute()
    return result.data[0] if result.data else None


def update_knowledge_base_visibility(kb_id: str, visibility: str) -> dict:
    db = _supabase()
    updated = db.table("knowledge_bases").update({"visibility": visibility}).eq("id", kb_id).execute().data[0]
    for tg_id, (u, kb) in list(_USER_KB_CACHE.items()):
        if kb.get("id") == kb_id:
            _USER_KB_CACHE[tg_id] = (u, updated)
    return updated


def add_share_permission(kb_id: str, shared_with_user_id: str) -> dict:
    db = _supabase()
    existing = db.table("share_permissions").select("*").eq("knowledge_base_id", kb_id).eq("shared_with_user_id", shared_with_user_id).execute()
    if existing.data:
        return existing.data[0]
    return db.table("share_permissions").insert({
        "knowledge_base_id": kb_id,
        "shared_with_user_id": shared_with_user_id,
        "permission": "read",
    }).execute().data[0]


def remove_share_permission(kb_id: str, shared_with_user_id: str) -> None:
    _supabase().table("share_permissions").delete().eq("knowledge_base_id", kb_id).eq("shared_with_user_id", shared_with_user_id).execute()


# ---- Courses ----------------------------------------------------

def get_or_create_course(kb_id: str, owner_id: str, course_code: str, course_name: str, semester: str | None) -> dict:
    db = _supabase()
    result = db.table("courses").select("*").eq("knowledge_base_id", kb_id).eq("course_code", course_code).execute()
    if result.data:
        return result.data[0]
    return db.table("courses").insert({
        "knowledge_base_id": kb_id,
        "owner_id": owner_id,
        "course_code": course_code,
        "course_name": course_name,
        "semester": semester,
    }).execute().data[0]


def list_courses(kb_id: str) -> list[dict]:
    db = _supabase()
    return db.table("courses").select("*").eq("knowledge_base_id", kb_id).execute().data


# ---- Files ------------------------------------------------------

def save_file_metadata(payload: dict) -> dict:
    db = _supabase()
    return db.table("files").insert(payload).execute().data[0]


def list_files(kb_id: str, course_id: str | None = None, exam_type: str | None = None, file_category: str | None = None) -> list[dict]:
    db = _supabase()
    q = db.table("files").select("*, courses(course_code, course_name)").eq("knowledge_base_id", kb_id)
    if course_id:
        q = q.eq("course_id", course_id)
    if exam_type:
        q = q.eq("exam_type", exam_type)
    if file_category:
        q = q.eq("file_category", file_category)
    return q.order("uploaded_at", desc=True).execute().data


def get_file_by_id(file_id: str) -> dict | None:
    db = _supabase()
    result = db.table("files").select("*, courses(course_code, course_name), knowledge_bases(knowledge_id, owner_id, visibility)").eq("id", file_id).execute()
    return result.data[0] if result.data else None


def update_file_topic(file_id: str, topic: str) -> dict | None:
    """Update a file's topic (used to extend/fire a screenshot's expiry)."""
    res = _supabase().table("files").update({"topic": topic}).eq("id", file_id).execute()
    return res.data[0] if res.data else None


def delete_file(file_id: str, owner_id: str) -> bool:
    db = _supabase()
    res = db.table("files").delete().eq("id", file_id).eq("owner_id", owner_id).execute()
    return bool(res.data)


def delete_course(course_id: str, owner_id: str) -> bool:
    db = _supabase()
    res = db.table("courses").delete().eq("id", course_id).eq("owner_id", owner_id).execute()
    return bool(res.data)


def get_knowledge_base_by_id(kb_id: str) -> dict | None:
    db = _supabase()
    result = db.table("knowledge_bases").select("*").eq("id", kb_id).execute()
    return result.data[0] if result.data else None


def count_files_in_kb(kb_id: str) -> int:
    db = _supabase()
    return db.table("files").select("id", count="exact").eq("knowledge_base_id", kb_id).execute().count or 0


def get_user_telegram_id(user_id: str) -> int | None:
    db = _supabase()
    res = db.table("users").select("telegram_id").eq("id", user_id).execute()
    return res.data[0]["telegram_id"] if res.data else None


# ---- OAuth Sessions ---------------------------------------------

def create_oauth_session(state: str, code_challenge: str, client_id: str, redirect_uri: str, scope: str) -> dict:
    db = _supabase()
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    return db.table("oauth_sessions").insert({
        "state": state,
        "code_challenge": code_challenge,
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": scope,
        "status": "pending",
        "expires_at": expires_at,
    }).execute().data[0]


def _oauth_session_expired(session: dict) -> bool:
    """BUG FIX: oauth_sessions.expires_at (10 min) was stored but never enforced."""
    raw = session.get("expires_at")
    if not raw:
        return False
    try:
        exp = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return True
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    return exp < datetime.now(timezone.utc)


def get_oauth_session(state: str) -> dict | None:
    db = _supabase()
    result = db.table("oauth_sessions").select("*").eq("state", state).execute()
    if not result.data:
        return None
    session = result.data[0]
    return None if _oauth_session_expired(session) else session


def get_oauth_session_by_id(session_id: str) -> dict | None:
    db = _supabase()
    result = db.table("oauth_sessions").select("*").eq("id", session_id).execute()
    return result.data[0] if result.data else None


def approve_oauth_session(state: str, user_id: str, knowledge_id: str, telegram_msg_id: int) -> dict:
    db = _supabase()
    code = secrets.token_urlsafe(32)
    return db.table("oauth_sessions").update({
        "status": "approved",
        "code": code,
        "user_id": user_id,
        "knowledge_id": knowledge_id,
        "telegram_notify_msg_id": telegram_msg_id,
    }).eq("state", state).execute().data[0]


def deny_oauth_session(state: str) -> None:
    db = _supabase()
    db.table("oauth_sessions").update({"status": "denied"}).eq("state", state).execute()


def use_oauth_code(code: str) -> dict | None:
    """Mark code as used and return the session. Returns None if not found/already used."""
    db = _supabase()
    result = db.table("oauth_sessions").select("*").eq("code", code).eq("status", "approved").execute()
    if not result.data:
        return None
    session = result.data[0]
    if _oauth_session_expired(session):  # BUG FIX: expired codes must not redeem
        return None
    db.table("oauth_sessions").update({"status": "used"}).eq("id", session["id"]).execute()
    return session


# ---- Access Tokens (Refresh Token store) ------------------------

def save_refresh_token(user_id: str, kb_id: str, client_id: str, scope: str, refresh_token: str, expires_days: int = 30) -> dict:
    db = _supabase()
    token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
    expires_at = (datetime.now(timezone.utc) + timedelta(days=expires_days)).isoformat()
    return db.table("access_tokens").insert({
        "user_id": user_id,
        "knowledge_base_id": kb_id,
        "client_id": client_id,
        "scope": scope,
        "refresh_token_hash": token_hash,
        "expires_at": expires_at,
    }).execute().data[0]


def validate_refresh_token(refresh_token: str) -> dict | None:
    db = _supabase()
    token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
    result = db.table("access_tokens").select("*").eq("refresh_token_hash", token_hash).eq("revoked", False).execute()
    if not result.data:
        return None
    record = result.data[0]
    if datetime.fromisoformat(record["expires_at"]) < datetime.now(timezone.utc):
        return None
    return record


def revoke_all_tokens_for_user(user_id: str) -> None:
    _supabase().table("access_tokens").update({"revoked": True}).eq("user_id", user_id).execute()


def revoke_refresh_token(record_id: str) -> None:
    """Revoke one refresh token (used on rotation so the old token cannot be replayed)."""
    _supabase().table("access_tokens").update({"revoked": True}).eq("id", record_id).execute()


def list_active_tokens_for_user(user_id: str) -> list[dict]:
    db = _supabase()
    return (
        db.table("access_tokens")
        .select("id, client_id, scope, issued_at, expires_at")
        .eq("user_id", user_id)
        .eq("revoked", False)
        .order("issued_at", desc=True)
        .execute()
        .data
    )


# ---- Access Control check ---------------------------------------

def can_access_kb(kb_record: dict, caller_user_id: str | None) -> bool:
    """Returns True if caller is allowed to read this Knowledge Base."""
    visibility = kb_record.get("visibility", "private")
    owner_id = kb_record.get("owner_id")

    if visibility == "public":
        return True
    if caller_user_id is None:
        return False
    if caller_user_id == owner_id:
        return True
    if visibility == "shared":
        db = _supabase()
        result = db.table("share_permissions").select("id").eq(
            "knowledge_base_id", kb_record["id"]
        ).eq("shared_with_user_id", caller_user_id).execute()
        return bool(result.data)
    return False


def can_access_file(file_record: dict, caller_user_id: str | None) -> bool:
    """Returns True if caller is allowed to read this file."""
    kb = file_record.get("knowledge_bases", {})
    kb_with_id = {
        "id": file_record["knowledge_base_id"],
        "owner_id": kb.get("owner_id"),
        "visibility": kb.get("visibility", "private"),
    }
    return can_access_kb(kb_with_id, caller_user_id)
