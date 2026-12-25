"""
GradeMate Application Configuration Module.
Defines environment-specific configuration classes following 12-factor principles.
"""

import os
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

BASE_DIR = Path(__file__).resolve().parent.parent


def resolve_production_database_config():
    """
    Resolve hosted PostgreSQL connection URI and SQLAlchemy engine options.
    Supports Vercel Marketplace Postgres, Neon, Supabase, Prisma Postgres, and pg8000 fallback.
    """
    database_url = (
        os.getenv("DATABASE_URL_POOLED")
        or os.getenv("DATABASE_URL")
        or os.getenv("STORAGE_DATABASE_URL")
        or os.getenv("POSTGRES_URL")
        or os.getenv("STORAGE_POSTGRES_URL")
        or os.getenv("POSTGRES_PRISMA_URL")
        or os.getenv("STORAGE_POSTGRES_PRISMA_URL")
        or os.getenv("NEON_DATABASE_URL")
        or os.getenv("POSTGRES_URL_NON_POOLING")
        or os.getenv("STORAGE_DATABASE_URL_UNPOOLED")
        or os.getenv("STORAGE_POSTGRES_URL_NON_POOLING")
    )

    engine_options = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    if not database_url:
        fallback_db = (
            Path("/tmp") / "grademate_prod.db"
            if os.name != "nt"
            else BASE_DIR / "instance" / "grademate.db"
        )
        return f"sqlite:///{fallback_db}", engine_options

    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    has_psycopg2 = False
    try:
        import psycopg2  # noqa: F401
        has_psycopg2 = True
    except ImportError:
        has_psycopg2 = False

    if not has_psycopg2 and database_url.startswith("postgresql://"):
        # Pure-Python pg8000 fallback when native libpq/psycopg2 is absent
        parsed = urlparse(database_url)
        query_params = parse_qs(parsed.query, keep_blank_values=True)
        sslmode = (query_params.pop("sslmode", ["require"])[0] or "require").lower()
        query_params.pop("channel_binding", None)
        query_params.pop("pgbouncer", None)
        clean_query = urlencode(query_params, doseq=True)
        database_url = urlunparse(parsed._replace(scheme="postgresql+pg8000", query=clean_query))
        if sslmode != "disable":
            engine_options["connect_args"] = {"ssl_context": True}

    return database_url, engine_options


class BaseConfig:
    """Base configuration common to all environments."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-replace-in-production")
    APP_NAME = os.getenv("APP_NAME", "GradeMate")
    APP_VERSION = os.getenv("APP_VERSION", "1.0.0")

    # SQLAlchemy
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session & Cookie Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(
        days=int(os.getenv("PERMANENT_SESSION_LIFETIME_DAYS", 7))
    )

    # Maximum payload size (16 MB)
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    # Security Headers default
    SECURITY_HEADERS_ENABLED = True


class DevelopmentConfig(BaseConfig):
    """Local development environment configuration."""

    DEBUG = True
    TESTING = False
    SESSION_COOKIE_SECURE = False

    # Default to SQLite database located in instance directory
    INSTANCE_PATH = BASE_DIR / "instance"
    INSTANCE_PATH.mkdir(exist_ok=True)
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{INSTANCE_PATH / 'grademate.db'}"
    )


class TestingConfig(BaseConfig):
    """Automated testing environment configuration."""

    DEBUG = True
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test-secret-key-strictly-for-automated-tests"
    SESSION_COOKIE_SECURE = False
    SERVER_NAME = "localhost"


class ProductionConfig(BaseConfig):
    """Production deployment environment configuration."""

    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "True").lower() in ("true", "1", "yes")

    # Hosted Database URL (e.g. Neon, Supabase, Vercel Postgres, Prisma Postgres)
    SQLALCHEMY_DATABASE_URI, SQLALCHEMY_ENGINE_OPTIONS = resolve_production_database_config()


# Mapping of config names to configuration classes
config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
