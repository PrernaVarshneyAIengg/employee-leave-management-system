"""Configuration for the Leave Management API.

All secrets are read from environment variables (loaded from a local
``.env`` file that is excluded from Git). Nothing sensitive is hard-coded.
"""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load variables from server/.env when the file exists.
load_dotenv(BASE_DIR / ".env")


class Config:
    """Default (development / production) configuration."""

    # --- Secrets (must be provided through the environment) ---------------
    SECRET_KEY = os.environ.get("SECRET_KEY")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY")

    # --- Authentication ----------------------------------------------------
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.environ.get("JWT_EXPIRES_MINUTES", "30"))
    )

    # --- Database ----------------------------------------------------------
    # SQLite by default (stored in server/instance/). For MySQL use e.g.
    # mysql+pymysql://user:password@localhost/leave_db
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///leave_management.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Caching -----------------------------------------------------------
    CACHE_TYPE = os.environ.get("CACHE_TYPE", "SimpleCache")
    CACHE_DEFAULT_TIMEOUT = int(os.environ.get("CACHE_TTL_SECONDS", "60"))

    # --- Logging -----------------------------------------------------------
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    LOG_DIR = os.environ.get("LOG_DIR", str(BASE_DIR / "logs"))

    TESTING = False


class TestingConfig(Config):
    """Isolated configuration used by pytest (never touches real data)."""

    TESTING = True
    # In-memory database: created and destroyed for every test.
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    # Throw-away values that are only valid inside the test suite.
    SECRET_KEY = "test-only-secret-key-not-for-real-use-0123456789"
    JWT_SECRET_KEY = "test-only-jwt-secret-key-not-for-real-use-0123456789"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=5)
    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 60
