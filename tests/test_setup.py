"""
Tests for Project Setup and Application Factory (Milestone 1).
"""


def test_app_creation_and_config(app):
    """Verify application factory initializes correctly under testing configuration."""
    assert app is not None
    assert app.config["TESTING"] is True
    assert app.config["WTF_CSRF_ENABLED"] is False
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"


def test_health_check_endpoint(client):
    """Verify operational health check endpoint returns 200 and expected payload."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert data["service"] == "GradeMate"
    assert data["version"] == "1.0.0"


def test_landing_page_renders(client):
    """Verify landing page loads successfully with 200 OK and brand typography."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"GradeMate" in response.data
    assert b"Master Your Academic Trajectory" in response.data


def test_security_headers_applied(client):
    """Verify standard security headers are injected into HTTP responses."""
    response = client.get("/")
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "Content-Security-Policy" in response.headers


def test_custom_404_page(client):
    """Verify navigating to a non-existent route returns 404 with custom template."""
    response = client.get("/non-existent-route-for-testing")
    assert response.status_code == 404
    assert b"Page Not Found" in response.data
