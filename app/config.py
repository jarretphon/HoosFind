import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.environ.get("DB_PORT", "3306"))
    DB_NAME = os.environ.get("DB_NAME", "hoosfind")
    DB_USER = os.environ.get("DB_USER", "hoosfind_app")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "hoosfind-local-app")
    SESSION_COOKIE_SECURE = os.environ.get("SECURE_COOKIES") == "1"
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = 21 * 1024 * 1024
