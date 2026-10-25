"""
Pytest Configuration and Fixtures.
Provides isolated test application instance and test client.
"""

import pytest

from app import create_app
from app.extensions import db


@pytest.fixture(scope="session")
def app():
    """Session-wide test Flask application instance."""
    app_instance = create_app("testing")

    with app_instance.app_context():
        db.create_all()
        yield app_instance
        db.drop_all()


@pytest.fixture
def client(app):
    """Test client for issuing simulated HTTP requests."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Test CLI runner for invoking Click commands."""
    return app.test_cli_runner()
