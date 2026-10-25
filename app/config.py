"""
GradeMate Application Configuration Module.
Defines environment-specific configuration classes following 12-factor principles.
"""

import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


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
    SESSION_COOKIE_SECURE = True

    # Database URL must be explicitly set in production
    database_url = os.getenv("DATABASE_URL")
    if database_url and database_url.startswith("postgres://"):
        # Fix legacy Heroku/Render URI scheme to modern SQLAlchemy format
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    SQLALCHEMY_DATABASE_URI = database_url


# Mapping of config names to configuration classes
config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
