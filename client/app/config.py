"""Configuration for the Flask client (UI) application.

Secrets come from environment variables loaded from ``client/.env``
(excluded from Git).
"""

import os
from datetime import timedelta
from pathlib import Path

from cachelib.file import FileSystemCache
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _env_flag(name: str, default: str = "0") -> bool:
    """Read a boolean flag such as ``1`` / ``true`` from the environment."""
    return os.environ.get(name, default).lower() in ("1", "true", "yes")


class Config:
    """Default (development / production) configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY")

    # Where the REST API lives (server-side calls only; never sent to browser).
    API_BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:5000")
    API_TIMEOUT_SECONDS = int(os.environ.get("API_TIMEOUT_SECONDS", "10"))

    # Server-side sessions: the browser only holds an opaque session id, so
    # the API access token never reaches the browser.
    SESSION_TYPE = "cachelib"
    SESSION_CACHELIB = FileSystemCache(str(BASE_DIR / "flask_session"), threshold=500)
    SESSION_PERMANENT = False
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)

    # Cookie hardening. Set SESSION_COOKIE_SECURE=1 when serving over HTTPS.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _env_flag("SESSION_COOKIE_SECURE")

    # CSRF tokens stay valid for the whole session.
    WTF_CSRF_TIME_LIMIT = None

    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    LOG_DIR = os.environ.get("LOG_DIR", str(BASE_DIR / "logs"))

    TESTING = False


class TestingConfig(Config):
    """Configuration used by pytest (no real API, no real secrets)."""

    TESTING = True
    SECRET_KEY = "test-only-client-secret-key-0123456789"
    API_BASE_URL = "http://api.test"
    WTF_CSRF_ENABLED = False  # Re-enabled explicitly in the CSRF test.
