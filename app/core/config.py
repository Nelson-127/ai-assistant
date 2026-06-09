import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "qwen3:4b")
HEAVY_MODEL = os.getenv("HEAVY_MODEL", "qwen3:8b")
APP_NAME = os.getenv("APP_NAME", "Lewis")
APP_VERSION = os.getenv("APP_VERSION", "0.3.0")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./lewis.db",
)

SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production-lewis-2026")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10080"))

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")

CHAT_HISTORY_LIMIT = int(os.getenv("CHAT_HISTORY_LIMIT", "10"))
CHAT_HISTORY_API_LIMIT = int(os.getenv("CHAT_HISTORY_API_LIMIT", "50"))
MEMORY_LIMIT = int(os.getenv("MEMORY_LIMIT", "30"))

MEMORY_EXTRACT_ENABLED = os.getenv("MEMORY_EXTRACT_ENABLED", "true").lower() in (
    "1",
    "true",
    "yes",
)
LEGACY_CHAT_ENABLED = os.getenv("LEGACY_CHAT_ENABLED", "false").lower() in (
    "1",
    "true",
    "yes",
)

HEAVY_KEYWORDS = tuple(
    k.strip().lower()
    for k in os.getenv(
        "HEAVY_KEYWORDS",
        "architecture,architect,analyze,analysis,reason,debug,code,refactor,"
        "design,implement,algorithm,sql,api,security,performance,plan,strategy",
    ).split(",")
    if k.strip()
)
HEAVY_MIN_MESSAGE_LENGTH = int(os.getenv("HEAVY_MIN_MESSAGE_LENGTH", "800"))
