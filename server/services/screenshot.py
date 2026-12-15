"""Temporary screenshot helpers — short ID + optional expiry, stored in `topic`.

Design note: the code + expiry are encoded in the existing free-text `topic`
column (``SHOT-A3K9|exp:<iso8601|never>|<caption>``) instead of new DB
columns, so this feature deploys on Render+Supabase with ZERO migration.
The student-facing ID shown by the bot (e.g. ``SHOT-A3K9``) is what they
tell ChatGPT when several screenshots exist, so the AI can pick the exact
one instead of guessing the latest. Pure functions only — unit-testable
without Telegram/Supabase.
"""
from __future__ import annotations

import re
import secrets
from datetime import datetime, timezone
from typing import Iterable, Optional

# Unambiguous charset: no 0/O/1/I so IDs are easy to read aloud / type.
_CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_TOPIC_RE = re.compile(r"^SHOT-([A-Z2-9]{4})\|exp:([^|]*)\|(.*)$", re.DOTALL)


def generate_screenshot_code(existing: Iterable[str] = (), length: int = 4) -> str:
    """Generate a unique raw code (e.g. 'A3K9'), avoiding codes already in use."""
    taken = {normalize_screenshot_code(c) for c in existing}
    taken.discard("")
    for _ in range(100):
        code = "".join(secrets.choice(_CODE_CHARS) for _ in range(length))
        if code not in taken:
            return code
    # Practically unreachable (32^4 space); widen rather than ever collide.
    return generate_screenshot_code(existing, length=length + 1)


def normalize_screenshot_code(value: object) -> str:
    """Accept 'A3K9', 'SHOT-A3K9', 'shot a3k9', '#A3K9' -> 'A3K9' (or '')."""
    if not value:
        return ""
    clean = str(value).strip().upper().lstrip("#")
    clean = clean.replace(" ", "").replace("_", "-")
    if clean.startswith("SHOT-"):
        clean = clean[5:]
    elif clean.startswith("SHOT"):
        clean = clean[4:]
    clean = clean.replace("-", "")
    return clean if re.fullmatch(r"[A-Z2-9]{4,8}", clean or "") else ""


def format_screenshot_id(raw_code: str) -> str:
    return f"SHOT-{raw_code.upper()}"


def encode_screenshot_topic(raw_code: str, expires_at: Optional[str], caption: Optional[str] = None) -> str:
    caption = " ".join(str(caption or "").split()).replace("|", "-")[:180]
    # Keep the trailing separator even with an empty caption: the parser
    # expects all three segments.
    return f"SHOT-{raw_code.upper()}|exp:{expires_at or 'never'}|{caption}"


def parse_screenshot_topic(topic: object) -> Optional[dict]:
    """Parse an encoded screenshot topic. Returns None for ordinary files."""
    if not topic or not isinstance(topic, str):
        return None
    m = _TOPIC_RE.match(topic.strip())
    if not m:
        return None
    expires_raw = m.group(2).strip()
    return {
        "code": m.group(1),
        "screenshot_id": format_screenshot_id(m.group(1)),
        "expires_at": None if expires_raw in ("", "never", "None") else expires_raw,
        "caption": m.group(3).strip(),
    }


def screenshot_expires_at(expires_at: Optional[str]) -> Optional[datetime]:
    if not expires_at:
        return None
    try:
        exp = datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))
    except ValueError:
        return None
    return exp if exp.tzinfo else exp.replace(tzinfo=timezone.utc)


def is_screenshot_expired(parsed: Optional[dict], now: Optional[datetime] = None) -> bool:
    if not parsed or not parsed.get("expires_at"):
        return False
    exp = screenshot_expires_at(parsed["expires_at"])
    if exp is None:
        return False
    return exp < (now or datetime.now(timezone.utc))


def screenshot_remaining_seconds(parsed: Optional[dict], now: Optional[datetime] = None) -> Optional[int]:
    """Seconds until expiry; None = permanent (or not a screenshot)."""
    if not parsed or not parsed.get("expires_at"):
        return None
    exp = screenshot_expires_at(parsed["expires_at"])
    if exp is None:
        return None
    return int((exp - (now or datetime.now(timezone.utc))).total_seconds())


def extract_screenshots(files: Iterable[dict], include_expired: bool = False, now: Optional[datetime] = None):
    """[(row, parsed), ...] for screenshot rows, newest first (input order kept)."""
    out = []
    for row in files or []:
        parsed = parse_screenshot_topic(row.get("topic") if isinstance(row, dict) else None)
        if not parsed:
            continue
        if not include_expired and is_screenshot_expired(parsed, now):
            continue
        out.append((row, parsed))
    return out


def find_screenshot_by_code(files: Iterable[dict], code_input: object, include_expired: bool = False, now: Optional[datetime] = None):
    """Find screenshot row by ID suffix ('A3K9' / 'SHOT-A3K9'). Returns (row, parsed) or (None, None)."""
    wanted = normalize_screenshot_code(code_input)
    if not wanted:
        return None, None
    for row, parsed in extract_screenshots(files, include_expired=True, now=now):
        if parsed["code"] == wanted:
            if include_expired or not is_screenshot_expired(parsed, now):
                return row, parsed
            return None, parsed  # expired: signal via parsed so caller can say so
    return None, None


def latest_screenshot(files: Iterable[dict], now: Optional[datetime] = None):
    """Most recent unexpired screenshot (rows are assumed newest-first)."""
    shots = extract_screenshots(files, include_expired=False, now=now)
    return shots[0] if shots else (None, None)
