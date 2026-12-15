"""Shared Knowledge Base & File access resolution — zero duplication between MCP and REST."""
from __future__ import annotations
from typing import Optional
from database import repository as repo


def resolve_accessible_kb(
    caller_user_id: Optional[str],
    caller_kb_id: Optional[str],
    requested_knowledge_id: Optional[str] = None,
) -> dict:
    """Resolve the target Knowledge Base and enforce visibility / sharing permissions.

    Raises:
        LookupError: if requested Knowledge ID or KB does not exist.
        PermissionError: if caller is not allowed to access the KB or is unauthenticated.
    """
    if requested_knowledge_id and requested_knowledge_id.strip():
        kid = requested_knowledge_id.strip().upper()
        kb = repo.get_knowledge_base_by_kid(kid)
        if not kb:
            raise LookupError(f"Knowledge ID '{requested_knowledge_id}' not found.")
        if not repo.can_access_kb(kb, caller_user_id):
            raise PermissionError(
                f"Knowledge Base '{kid}' is {kb.get('visibility', 'private')}. "
                "Ask the owner to /share with you or set /visibility to public, or sign in via OAuth."
            )
        return kb

    if caller_kb_id:
        kb = repo.get_knowledge_base_by_id(caller_kb_id)
        if not kb:
            raise LookupError("Your Knowledge Base could not be found.")
        return kb

    raise PermissionError(
        "Authentication required. Connect via /connect in Telegram, or provide a public Knowledge ID."
    )


def get_accessible_file(file_id: str, caller_user_id: Optional[str]) -> dict:
    """Fetch a file by ID and enforce strict ownership / visibility / share checks."""
    f = repo.get_file_by_id(file_id)
    if not f:
        raise LookupError(f"File '{file_id}' not found.")
    if not repo.can_access_file(f, caller_user_id):
        raise PermissionError("You do not have permission to access this file.")
    # Temporary screenshots stop being accessible the moment they expire,
    # for MCP and REST alike (bot /shots is the only place they still list).
    from server.services.screenshot import is_screenshot_expired, parse_screenshot_topic

    parsed = parse_screenshot_topic(f.get("topic"))
    if parsed and is_screenshot_expired(parsed):
        raise LookupError(
            f"Screenshot {parsed['screenshot_id']} expired at {parsed['expires_at']}. "
            "Ask the student to send a new screenshot with /shot."
        )
    return f
