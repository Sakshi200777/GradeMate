"""
Pytest Configuration and Fixtures.
Provides isolated test application instance, in-memory database, and fresh test client per test.
"""

import pytest

from app import create_app
from app.extensions import db


@pytest.fixture
def app():
    """Function-scoped test Flask application instance with pristine in-memory database."""
    app_instance = create_app("testing")

    with app_instance.app_context():
        db.create_all()
        yield app_instance
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Function-scoped test client for issuing simulated HTTP requests."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Test CLI runner for invoking Click commands."""
    return app.test_cli_runner()
