"""
Tests for Student Authentication and Session Management (Milestone 2).
"""

from app.models.user import User


def test_register_success(client, app):
    """Verify new student can register an account and is redirected to dashboard."""
    response = client.post(
        "/auth/register",
        data={
            "full_name": "Test Student",
            "email": "test@student.edu",
            "password": "Password123!",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Welcome to GradeMate, Test Student" in response.data

    with app.app_context():
        user = User.query.filter_by(email="test@student.edu").first()
        assert user is not None
        assert user.full_name == "Test Student"
        assert user.check_password("Password123!") is True


def test_register_duplicate_email(client):
    """Verify registering an already existing email prevents duplicate creation."""
    # First registration
    client.post(
        "/auth/register",
        data={
            "full_name": "First User",
            "email": "duplicate@student.edu",
            "password": "Password123!",
        },
        follow_redirects=True,
    )
    client.get("/auth/logout")

    # Second registration with same email
    response = client.post(
        "/auth/register",
        data={
            "full_name": "Second User",
            "email": "duplicate@student.edu",
            "password": "Password123!",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"An account with that email already exists" in response.data


def test_register_short_password(client):
    """Verify passwords shorter than 8 characters fail validation."""
    response = client.post(
        "/auth/register",
        data={
            "full_name": "Short Password",
            "email": "short@student.edu",
            "password": "short",
        },
    )
    assert response.status_code == 200
    assert b"Password must be at least 8 characters long" in response.data


def test_login_success(client):
    """Verify valid credentials authenticate successfully and redirect to dashboard."""
    # Register first
    client.post(
        "/auth/register",
        data={
            "full_name": "Login User",
            "email": "login@student.edu",
            "password": "Password123!",
        },
    )
    client.get("/auth/logout")

    # Perform login
    response = client.post(
        "/auth/login",
        data={
            "email": "login@student.edu",
            "password": "Password123!",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Welcome back, Login User!" in response.data
    assert b"Academic Dashboard" in response.data or b"Welcome back" in response.data


def test_login_invalid_password(client):
    """Verify invalid password does not log the student in."""
    client.post(
        "/auth/register",
        data={
            "full_name": "Bad Pass User",
            "email": "badpass@student.edu",
            "password": "CorrectPassword123!",
        },
    )
    client.get("/auth/logout")

    response = client.post(
        "/auth/login",
        data={
            "email": "badpass@student.edu",
            "password": "WrongPassword123!",
        },
    )
    assert response.status_code == 200
    assert b"Invalid email or password" in response.data


def test_login_nonexistent_user(client):
    """Verify login with unregistered email fails gracefully."""
    response = client.post(
        "/auth/login",
        data={
            "email": "nobody@student.edu",
            "password": "SomePassword123!",
        },
    )
    assert response.status_code == 200
    assert b"Invalid email or password" in response.data


def test_logout(client):
    """Verify logout terminates session and redirects to public landing."""
    client.post(
        "/auth/register",
        data={
            "full_name": "Logout Student",
            "email": "logout@student.edu",
            "password": "Password123!",
        },
        follow_redirects=True,
    )

    response = client.get("/auth/logout", follow_redirects=True)
    assert response.status_code == 200
    assert b"You have been signed out successfully" in response.data


def test_dashboard_requires_login(client):
    """Verify unauthenticated access to /dashboard redirects to login."""
    client.get("/auth/logout")
    response = client.get("/dashboard/", follow_redirects=False)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]
