"""
Tests for Student Profile Blueprint.
Verifies profile view, edit, validation, avatar upload, and removal.
"""

import io
import os
from decimal import Decimal

import pytest

from app.extensions import db
from app.models.user import User


@pytest.fixture
def auth_student(client):
    """Creates and logs in a test student."""
    user = User(
        email="student.test@gurugramuniv.ac.in",
        full_name="Sakshi Saini",
        grading_scale="gurugram_10",
        target_cgpa=Decimal("9.20"),
    )
    user.set_password("SecurePass123!")
    db.session.add(user)
    db.session.commit()

    # Login
    client.post(
        "/auth/login",
        data={"email": "student.test@gurugramuniv.ac.in", "password": "SecurePass123!"},
        follow_redirects=True,
    )
    return user


def test_profile_requires_login(client):
    """Anonymous visitors should be redirected to login."""
    response = client.get("/profile/", follow_redirects=False)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_profile_view_renders(client, auth_student):
    """Authenticated student can view their academic profile."""
    response = client.get("/profile/")
    assert response.status_code == 200
    assert b"Sakshi Saini" in response.data
    assert b"Gurugram University" in response.data
    assert b"Artificial Intelligence &amp; Machine Learning" in response.data or b"Artificial Intelligence" in response.data


def test_profile_edit_form_renders(client, auth_student):
    """Edit profile form renders with existing user fields."""
    response = client.get("/profile/edit")
    assert response.status_code == 200
    assert b"Sakshi Saini" in response.data
    assert b"Edit Academic Profile" in response.data


def test_profile_edit_post_success(client, auth_student, app):
    """Posting updated fields updates student in database."""
    response = client.post(
        "/profile/edit",
        data={
            "full_name": "Sakshi Saini Updated",
            "student_id": "2301010042",
            "phone": "+91 9876543210",
            "college_name": "UTD Gurugram University",
            "university_name": "Gurugram University",
            "course": "B.Tech",
            "branch": "Artificial Intelligence & Machine Learning",
            "current_year": "3",
            "current_semester": "5",
            "admission_year": "2023",
            "target_cgpa": "9.50",
            "bio": "Passionate about NLP and Deep Learning.",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Your profile information has been successfully updated" in response.data

    with app.app_context():
        user = db.session.get(User, auth_student.id)
        assert user.full_name == "Sakshi Saini Updated"
        assert user.student_id == "2301010042"
        assert user.current_year == 3
        assert user.current_semester == 5
        assert user.target_cgpa == Decimal("9.50")
        assert "Passionate about NLP" in user.bio


def test_profile_avatar_upload_and_removal(client, auth_student, app):
    """Student can upload an avatar image, and subsequently remove it."""
    # 1. Create a dummy PNG byte stream
    avatar_bytes = io.BytesIO(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4")
    
    upload_res = client.post(
        "/profile/edit",
        data={
            "full_name": "Sakshi Saini",
            "profile_pic": (avatar_bytes, "avatar.png"),
            "current_year": "2",
            "current_semester": "4",
            "admission_year": "2023",
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert upload_res.status_code == 200

    saved_filename = None
    with app.app_context():
        user = db.session.get(User, auth_student.id)
        assert user.profile_pic is not None
        assert user.profile_pic.startswith(f"avatar_{user.id}_")
        assert user.profile_pic.endswith(".png")
        saved_filename = user.profile_pic

        # Verify file is stored in static/uploads/avatars
        avatar_path = os.path.join(app.root_path, "static", "uploads", "avatars", saved_filename)
        assert os.path.isfile(avatar_path)

    # 2. Remove avatar
    remove_res = client.post("/profile/remove-avatar", follow_redirects=True)
    assert remove_res.status_code == 200
    assert b"Profile picture removed" in remove_res.data

    with app.app_context():
        user = db.session.get(User, auth_student.id)
        assert user.profile_pic is None


def test_profile_rejects_invalid_file_extension(client, auth_student, app):
    """Uploading a non-image file like .txt or .exe must be rejected."""
    fake_file = io.BytesIO(b"malicious script or text")
    response = client.post(
        "/profile/edit",
        data={
            "full_name": "Sakshi Saini",
            "profile_pic": (fake_file, "script.exe"),
            "current_year": "2",
            "current_semester": "4",
            "admission_year": "2023",
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Only JPG, JPEG, PNG, and WEBP image files are allowed" in response.data

    with app.app_context():
        user = db.session.get(User, auth_student.id)
        assert user.profile_pic is None

