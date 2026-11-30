"""HMAC-signed short-lived file proxy URL generator & validator."""
import hashlib
import hmac
import time
from config import SIGNED_URL_SECRET, SIGNED_URL_TTL, PUBLIC_BASE_URL


def generate_signed_download_url(file_id: str, ttl: int = SIGNED_URL_TTL) -> str:
    exp = int(time.time()) + ttl
    sig = _make_sig(file_id, exp)
    return f"{PUBLIC_BASE_URL}/api/files/{file_id}/download?exp={exp}&sig={sig}"


def generate_signed_preview_url(file_id: str, ttl: int = SIGNED_URL_TTL) -> str:
    exp = int(time.time()) + ttl
    sig = _make_sig(file_id, exp)
    return f"{PUBLIC_BASE_URL}/api/files/{file_id}/pages/{{page}}?exp={exp}&sig={sig}"


def verify_signed_url(file_id: str, exp: int, sig: str) -> bool:
    if int(time.time()) > exp:
        return False
    expected = _make_sig(file_id, exp)
    return hmac.compare_digest(expected, sig)


def _make_sig(file_id: str, exp: int) -> str:
    msg = f"{file_id}:{exp}".encode()
    return hmac.new(SIGNED_URL_SECRET.encode(), msg, hashlib.sha256).hexdigest()
