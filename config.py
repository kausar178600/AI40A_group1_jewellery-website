"""Application configuration classes for JewelNest."""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class BaseConfig:
    """Shared defaults across all environments."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    APP_NAME = "JewelNest"
    APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://127.0.0.1:5000").rstrip("/")

    # Database settings (PyMySQL, no ORM)
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = int(os.environ.get("DB_PORT", "3306"))
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "jewelnest")
    DB_CHARSET = "utf8mb4"

    # Session & Cookie Security (US-03)
    SESSION_COOKIE_NAME = "jewelnest_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

    # CSRF Protection
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    # Auth & Token Lifetimes
    EMAIL_VERIFICATION_TTL_HOURS = 24
    PASSWORD_RESET_TTL_MINUTES = 30
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_LOCKOUT_MINUTES = 15

    # Mail Service
    MAIL_MODE = os.environ.get("MAIL_MODE", "console").strip().lower()
    MAIL_FROM = os.environ.get("MAIL_FROM", "no-reply@jewelnest.local")
    SMTP_HOST = os.environ.get("SMTP_HOST", "localhost")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "1025"))
    SMTP_USERNAME = os.environ.get("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    SMTP_USE_TLS = _as_bool(os.environ.get("SMTP_USE_TLS"), default=False)

    # Safe Product Image Uploads (US-11)
    UPLOAD_FOLDER = str(BASE_DIR / "app" / "static" / "uploads" / "products")
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH_MB", "5")) * 1024 * 1024

    # Catalogue pagination
    PRODUCTS_PER_PAGE = 9


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG = True
    TESTING = False
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-only-fallback-do-not-use-in-prod"


class TestingConfig(BaseConfig):
    """Automated pytest configuration."""

    DEBUG = False
    TESTING = True
    DB_NAME = os.environ.get("TEST_DB_NAME", "jewelnest_test")
    SECRET_KEY = os.environ.get("SECRET_KEY") or "test-only-secret-key"
    WTF_CSRF_ENABLED = True
    MAIL_MODE = "console"


class ProductionConfig(BaseConfig):
    """Production configuration requiring environment secrets and secure cookies."""

    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True

    def __init__(self) -> None:
        if not self.SECRET_KEY:
            raise RuntimeError("SECRET_KEY environment variable must be set in production.")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env_name: str | None = None) -> type[BaseConfig]:
    """Return the config class matching FLASK_ENV or explicit env_name."""
    key = (env_name or os.environ.get("FLASK_ENV", "development")).strip().lower()
    return CONFIG_MAP.get(key, DevelopmentConfig)
