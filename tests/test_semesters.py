"""
Integration tests for Semester CRUD and Multi-Tenant Student Isolation.
"""

from app.models.semester import Semester
from app.models.user import User


def register_and_login(client, name="Alice Student", email="alice@college.edu"):
    """Helper to register and authenticate a student session."""
    client.post(
        "/auth/register",
        data={
            "full_name": name,
            "email": email,
            "password": "Password123!",
        },
        follow_redirects=True,
    )


def test_add_semester_and_verify_dashboard(client, app):
    """Verify student can create a semester and view computed metrics on dashboard."""
    register_and_login(client, "Bob Student", "bob@college.edu")

    # Add Semester 1 with 2 courses (marks-based: 85 + 92 = 177 / 200 -> 88.50%, SGPA 8.85)
    response = client.post(
        "/semesters/new",
        data={
            "semester_number": "1",
            "academic_term": "Fall 2024",
            "course_code[]": ["CS101", "MATH101"],
            "course_name[]": ["Intro to Computer Science", "Calculus I"],
            "marks_obtained[]": ["85", "92"],
            "max_marks[]": ["100", "100"],
            "grade_letter[]": ["A+", "O"],
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Semester 1 saved successfully" in response.data
    assert b"8.85" in response.data

    # Check dashboard reflects metrics
    dash_resp = client.get("/dashboard/")
    assert dash_resp.status_code == 200
    assert b"8.85" in dash_resp.data
    assert b"177" in dash_resp.data
    assert b"/ 200" in dash_resp.data
    assert b"Semester 1" in dash_resp.data


def test_edit_semester(client, app):
    """Verify student can edit a recorded semester and its marks."""
    register_and_login(client, "Charlie Student", "charlie@college.edu")

    # Create semester (80 / 100 -> SGPA 8.00)
    client.post(
        "/semesters/new",
        data={
            "semester_number": "1",
            "academic_term": "Term 1",
            "course_code[]": ["PHYS101"],
            "course_name[]": ["Physics I"],
            "marks_obtained[]": ["80"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["A+"],
        },
        follow_redirects=True,
    )

    with app.app_context():
        sem = Semester.query.filter_by(semester_number=1).first()
        assert sem is not None
        assert sem.sgpa == 8.00
        sem_id = sem.id

    # Edit semester (100 / 100 -> SGPA 10.00)
    response = client.post(
        f"/semesters/{sem_id}/edit",
        data={
            "semester_number": "1",
            "academic_term": "Term 1 Updated",
            "course_code[]": ["PHYS101"],
            "course_name[]": ["Physics I Advanced"],
            "marks_obtained[]": ["100"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["O"],
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"10.00" in response.data
    assert b"Physics I Advanced" in response.data


def test_user_isolation(client, app):
    """Verify Student B cannot access or modify Student A's semesters."""
    # Register Student A and create semester
    register_and_login(client, "Student A", "user_a@college.edu")
    client.post(
        "/semesters/new",
        data={
            "semester_number": "1",
            "academic_term": "Private Term",
            "course_code[]": ["PRIV101"],
            "course_name[]": ["Secret Project"],
            "credits[]": ["4.0"],
            "grade_letter[]": ["O"],
        },
        follow_redirects=True,
    )
    with app.app_context():
        sem_a = Semester.query.filter_by(academic_term="Private Term").first()
        assert sem_a is not None
        sem_a_id = sem_a.id

    # Log out and register Student B
    client.get("/auth/logout")
    register_and_login(client, "Student B", "user_b@college.edu")

    # Student B attempts to view Student A's semester
    resp_view = client.get(f"/semesters/{sem_a_id}")
    assert resp_view.status_code == 404

    # Student B attempts to delete Student A's semester
    resp_del = client.post(f"/semesters/{sem_a_id}/delete")
    assert resp_del.status_code == 404
