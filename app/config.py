"""Configuration is resolved by the factory after loading the local .env file."""

import os


def environment_config():
    return {
        "DATABASE_MODE": os.getenv("DATABASE_MODE", "demo"),
        "DATABASE_URL": os.getenv("DATABASE_URL", ""),
        "SECRET_KEY": os.getenv("SECRET_KEY", ""),
        "MAX_CONTENT_LENGTH": 30 * 1024 * 1024,
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true",
        "CSRF_ENABLED": True,
    }
