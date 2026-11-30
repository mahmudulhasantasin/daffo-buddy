"""Central configuration — reads from .env / environment variables."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

# ---- Telegram -------------------------------------------------------
BOT_TOKEN: str = os.environ["BOT_TOKEN"]
STORAGE_CHANNEL_ID: int = int(os.environ["STORAGE_CHANNEL_ID"])

# ---- Supabase -------------------------------------------------------
SUPABASE_URL: str = os.environ["SUPABASE_URL"]
SUPABASE_ANON_KEY: str = os.environ["SUPABASE_ANON_KEY"]
SUPABASE_SERVICE_ROLE_KEY: str = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

# ---- Server ---------------------------------------------------------
SERVER_HOST: str = os.getenv("SERVER_HOST", "0.0.0.0")
SERVER_PORT: int = int(os.getenv("SERVER_PORT", "8000"))
PUBLIC_BASE_URL: str = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")

# ---- OAuth 2.1 / JWT -----------------------------------------------
JWT_SECRET: str = os.environ["JWT_SECRET"]
JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE: int = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE", "1800"))   # 30 min
JWT_REFRESH_TOKEN_EXPIRE: int = int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE", "2592000"))  # 30 days

# ---- Signed Download URLs ------------------------------------------
SIGNED_URL_SECRET: str = os.environ["SIGNED_URL_SECRET"]
SIGNED_URL_TTL: int = int(os.getenv("SIGNED_URL_TTL", "300"))  # 5 minutes

# ---- File Limits ---------------------------------------------------
MAX_FILE_SIZE_BYTES: int = int(os.getenv("MAX_FILE_SIZE_BYTES", str(10 * 1024 * 1024)))  # 10 MB
MAX_INLINE_PDF_BYTES: int = int(os.getenv("MAX_INLINE_PDF_BYTES", "204800"))  # 200 KB

# ---- Logging -------------------------------------------------------
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

# ---- App Identity --------------------------------------------------
APP_NAME: str = "Daffo Buddy"
APP_VERSION: str = "0.1.0"
APP_DESCRIPTION: str = (
    "UniPilot File MCP — Free, Telegram-based academic file sharing "
    "and AI access system for university students."
)
