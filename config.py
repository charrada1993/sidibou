import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DB_DIR = BASE_DIR / "database"
DB_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
QR_DIR = BASE_DIR / "static" / "qr"
QR_DIR.mkdir(parents=True, exist_ok=True)


def _default_sqlite_uri() -> str:
    return f"sqlite:///{(DB_DIR / 'smart_menu.db').as_posix()}"


def _resolve_database_uri() -> str:
    env_url = os.getenv("DATABASE_URL", "").strip()
    if not env_url:
        return _default_sqlite_uri()
    if env_url.startswith("sqlite:///") and not env_url.startswith("sqlite:////"):
        rel_path = env_url.replace("sqlite:///", "", 1)
        if ":" not in rel_path and rel_path != ":memory:":
            abs_path = (BASE_DIR / rel_path).resolve()
            abs_path.parent.mkdir(parents=True, exist_ok=True)
            return f"sqlite:///{abs_path.as_posix()}"
    return env_url


class Config:
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = _resolve_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"future": True}

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

    UPLOAD_FOLDER = str(UPLOAD_DIR)
    QR_FOLDER = str(QR_DIR)
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "4")) * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_ENABLED = True

    SUPPORTED_LANGUAGES = ("fr", "en", "ar")
    DEFAULT_LANGUAGE = "fr"


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key-not-for-production"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    RATELIMIT_ENABLED = False
    SESSION_COOKIE_SECURE = False

