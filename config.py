from __future__ import annotations

import os
import secrets
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
PUBLIC_DIR = ROOT_DIR / "public"
DATA_DIR.mkdir(parents=True, exist_ok=True)

APP_NAME = "إسطبل الموريات للفروسية"
APP_SLUG = "al-muriyat-equestrian"
BUILD_ID = "al-muriyat-complete-2026-12-27"
VIDEO_VERSION = os.getenv("VIDEO_VERSION", "1")
TIMEZONE_NAME = "Asia/Muscat"
MUSCAT_TZ = ZoneInfo(TIMEZONE_NAME)

APP_ENV = os.getenv("APP_ENV", "").strip().lower()
IS_RENDER = os.getenv("RENDER", "").strip().lower() == "true"
IS_PRODUCTION = APP_ENV == "production" or IS_RENDER

_raw_database_url = os.getenv("DATABASE_URL", "").strip()
if IS_PRODUCTION:
    if not _raw_database_url:
        raise RuntimeError(
            "DATABASE_URL is required in production (PostgreSQL / Neon). "
            "Refusing to start with an ephemeral SQLite database."
        )
    if not (
        _raw_database_url.startswith("postgres://")
        or _raw_database_url.startswith("postgresql://")
        or _raw_database_url.startswith("postgresql+")
    ):
        raise RuntimeError(
            "DATABASE_URL must be a PostgreSQL connection URL in production. "
            "Silent fallback to SQLite is disabled."
        )
    DATABASE_URL = _raw_database_url
else:
    DATABASE_URL = _raw_database_url or f"sqlite:///{(DATA_DIR / 'al_muriyat.sqlite3').as_posix()}"


def _load_or_persist_secret() -> str:
    env_secret = os.getenv("APP_SECRET_KEY") or os.getenv("SECRET_KEY")
    if env_secret and len(env_secret) >= 16:
        return env_secret
    secret_path = DATA_DIR / ".runtime_secret"
    if secret_path.exists():
        val = secret_path.read_text(encoding="utf-8").strip()
        if len(val) >= 32:
            return val
    generated = secrets.token_urlsafe(48)
    tmp = DATA_DIR / ".runtime_secret.tmp"
    tmp.write_text(generated, encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(secret_path)
    return generated


APP_SECRET_KEY = _load_or_persist_secret()
SESSION_COOKIE_NAME = "am_session"
CSRF_COOKIE_NAME = "am_csrf"
SESSION_TTL_HOURS = int(os.getenv("SESSION_TTL_HOURS", "72"))
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true" if IS_PRODUCTION else "false").lower() == "true"

# Designated OWNER_ADMIN initial bootstrap values.
# No hardcoded fallback PIN exists anywhere in code. OWNER_PIN must be supplied via environment variable
# when bootstrapping a new OWNER_ADMIN account (hashed with Argon2id on first seed; never overwritten).
OWNER_PHONE_SEED = os.getenv("OWNER_PHONE", "97822377")
OWNER_PIN_SEED = os.getenv("OWNER_PIN", "").strip()
OWNER_USERNAME_SEED = os.getenv("OWNER_USERNAME", "owner_admin")
OWNER_DISPLAY_NAME = os.getenv("OWNER_DISPLAY_NAME", "مدير الإسطبل")

# Official WhatsApp Business Cloud API preparation (strictly disabled by default)
WHATSAPP_ENABLED = os.getenv("WHATSAPP_ENABLED", "false").lower() == "true"
WHATSAPP_API_URL = os.getenv("WHATSAPP_API_URL", "")
WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_BUSINESS_ACCOUNT_ID = os.getenv("WHATSAPP_BUSINESS_ACCOUNT_ID", "")
WHATSAPP_OWNER_RECIPIENT = os.getenv("WHATSAPP_OWNER_RECIPIENT", "")

# Rate limiting & account lockout
LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
LOGIN_WINDOW_SECONDS = int(os.getenv("LOGIN_WINDOW_SECONDS", "300"))
LOGIN_LOCKOUT_SECONDS = int(os.getenv("LOGIN_LOCKOUT_SECONDS", "600"))

# Core booking rules
PACKAGE_CREDIT_SIZE = 8
DEFAULT_SESSION_CAPACITY = 3
CANCELLATION_CUTOFF_MINUTES = 15
DEFAULT_BOOKING_HORIZON_DAYS = 60
