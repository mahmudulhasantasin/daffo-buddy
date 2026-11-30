"""JWT Bearer token middleware for FastAPI."""
from __future__ import annotations
from fastapi import Request, HTTPException, status
from jose import jwt, JWTError
from config import JWT_SECRET, JWT_ALGORITHM


def get_caller_from_request(request: Request) -> dict | None:
    """Extract and validate the Bearer JWT from Authorization header.
    Returns decoded payload dict, or None if no token present.
    Raises 401 if token is present but invalid.
    """
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth.removeprefix("Bearer ").strip()
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired access token: {e}",
            headers={"WWW-Authenticate": 'Bearer error="invalid_token"'},
        )


def require_caller(request: Request) -> dict:
    """Like get_caller_from_request but raises 401 if no token."""
    caller = get_caller_from_request(request)
    if caller is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please connect via /connect in Telegram.",
            headers={
                "WWW-Authenticate": (
                    'Bearer resource_metadata="'
                    + request.url.scheme + "://" + request.url.netloc
                    + '/.well-known/oauth-protected-resource"'
                )
            },
        )
    return caller
