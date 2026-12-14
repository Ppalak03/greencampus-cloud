import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

# Set FLASK_ENV=production on the hosting platform only (never on your own computer).
IS_PRODUCTION = os.environ.get("FLASK_ENV", "").lower() == "production"


def _database_uri():
    uri = os.environ.get("DATABASE_URL", "")
    # Some providers give "postgres://", SQLAlchemy needs "postgresql://"
    if uri.startswith("postgres://"):
        uri = uri.replace("postgres://", "postgresql://", 1)
    return uri or None


class BaseConfig:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = False
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    BEHIND_PROXY = False


class Config(BaseConfig):
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = _database_uri()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}  # copes with Neon waking from sleep
    SESSION_COOKIE_SECURE = IS_PRODUCTION
    REMEMBER_COOKIE_SECURE = IS_PRODUCTION
    BEHIND_PROXY = IS_PRODUCTION


class TestConfig(BaseConfig):
    SECRET_KEY = "test-secret-not-for-production"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    TESTING = True
    WTF_CSRF_ENABLED = False