import os
from datetime import timedelta

PLACEHOLDER_KEY = "dev-only-change-me"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", PLACEHOLDER_KEY)
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")  # falls back to instance/app.db
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session / cookie hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("FLASK_ENV") == "production"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)

    # Password reset. Links are emailed over SMTP when MAIL_SERVER is set.
    RESET_TOKEN_MINUTES = 30
    APP_BASE_URL = os.environ.get("APP_BASE_URL")  # e.g. https://ld.example.com (recommended in production)
    MAIL_SERVER = os.environ.get("MAIL_SERVER")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "1") == "1"
    MAIL_FROM = os.environ.get("MAIL_FROM", "no-reply@localhost")

    # Brute-force protection
    MAX_FAILED_LOGINS = 5
    LOCKOUT_MINUTES = 10


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    WTF_CSRF_ENABLED = False
