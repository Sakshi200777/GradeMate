"""
Tests for Persistent What-If Academic Planner Save & Edit Functionality.
Verifies database persistence, edit-in-place (no duplicates), refresh/re-login
retention, multi-client/device retrieval, user isolation, validation, and marks-based sync.
"""

from decimal import Decimal

import pytest

from app.extensions import db
from app.models.planner import PlannerTarget
from app.models.semester import Semester
from app.models.user import User


def _create_and_login_student(client, email, password="StrongPassword123!", full_name="Planner Student"):
    user = User(
        email=email,
        full_name=full_name,
        grading_scale="gurugram_10",
        target_cgpa=Decimal("8.50"),
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    client.post(
        "/auth/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )
    return user


def test_initial_planner_shows_save_target_and_loads_defaults(client):
    """When no PlannerTarget is saved yet, page renders Save Target and Not Saved Yet status."""
    _create_and_login_student(client, "initial.planner@gurugramuniv.ac.in")

    resp = client.get("/planner/")
    html = resp.get_data(as_text=True)

    assert resp.status_code == 200
    assert "Save Target" in html
    assert "Not Saved Yet" in html
    assert 'id="saveTargetBtn"' in html
    assert PlannerTarget.query.count() == 0


def test_save_target_persists_and_overrides_semester_defaults(client):
    """Saving target persists all 4 fields and never gets overwritten by semester totals on reload."""
    user = _create_and_login_student(client, "save.planner@gurugramuniv.ac.in")

    # Add a semester with different totals (e.g., 300 / 400 = 7.50 CGPA)
    sem = Semester(
        user_id=user.id,
        semester_number=1,
        academic_term="Sem 1",
        sgpa=Decimal("7.50"),
        total_marks_obtained=Decimal("300.00"),
        total_max_marks=Decimal("400.00"),
        marks_percentage=Decimal("75.00"),
    )
    db.session.add(sem)
    db.session.commit()

    save_resp = client.post(
        "/planner/save",
        json={
            "current_marks_obtained": "680.5",
            "current_max_marks": "800",
            "target_cgpa": "8.85",
            "upcoming_max_marks": "500",
        },
    )
    data = save_resp.get_json()

    assert save_resp.status_code == 200
    assert data["success"] is True
    assert data["message"] == "Your academic target has been saved successfully!"

    # Verify DB record
    assert PlannerTarget.query.filter_by(user_id=user.id).count() == 1
    saved = PlannerTarget.query.filter_by(user_id=user.id).first()
    assert float(saved.current_marks_obtained) == pytest.approx(680.5)
    assert float(saved.current_max_marks) == pytest.approx(800.0)
    assert float(saved.target_cgpa) == pytest.approx(8.85)
    assert float(saved.upcoming_max_marks) == pytest.approx(500.0)

    # Verify marks-based sync:
    # total_max = 800 + 500 = 1300; req_total = (8.85 / 10) * 1300 = 1150.5
    # req_upcoming = 1150.5 - 680.5 = 470.0; req_sgpa = (470 / 500) * 10 = 9.40
    assert data["result"]["required_marks"] == pytest.approx(470.0)
    assert data["result"]["required_sgpa"] == pytest.approx(9.40)
    assert data["result"]["status"] == "feasible"

    # Refresh page (GET /planner/) -> must load 680.5 / 800 / 8.85 / 500, NOT 300 / 400!
    reload_resp = client.get("/planner/")
    reload_html = reload_resp.get_data(as_text=True)

    assert reload_resp.status_code == 200
    assert "Target Saved" in reload_html
    assert "Edit Target" in reload_html
    assert 'value="680.5"' in reload_html
    assert 'value="800"' in reload_html
    assert 'value="8.85"' in reload_html
    assert 'value="500"' in reload_html
    assert "9.40" in reload_html
    assert "Required Marks: 470.0 / 500" in reload_html


def test_edit_target_updates_existing_record_without_duplicates(client):
    """Editing an existing target updates the same DB row in place without creating duplicates."""
    user = _create_and_login_student(client, "edit.planner@gurugramuniv.ac.in")

    # Initial save
    client.post(
        "/planner/save",
        json={
            "current_marks_obtained": "400",
            "current_max_marks": "500",
            "target_cgpa": "8.50",
            "upcoming_max_marks": "500",
        },
    )
    first_id = PlannerTarget.query.filter_by(user_id=user.id).first().id

    # Edit save
    edit_resp = client.post(
        "/planner/save",
        json={
            "current_marks_obtained": "450",
            "current_max_marks": "500",
            "target_cgpa": "9.00",
            "upcoming_max_marks": "500",
        },
    )
    edit_data = edit_resp.get_json()

    assert edit_resp.status_code == 200
    assert edit_data["success"] is True
    assert edit_data["message"] == "Your academic target has been saved successfully!"

    # Still exactly 1 row with the same ID
    assert PlannerTarget.query.filter_by(user_id=user.id).count() == 1
    assert PlannerTarget.query.count() == 1
    updated = PlannerTarget.query.filter_by(user_id=user.id).first()
    assert updated.id == first_id
    assert float(updated.current_marks_obtained) == pytest.approx(450.0)
    assert float(updated.target_cgpa) == pytest.approx(9.00)

    # Check recalculated values:
    # (0.90 * 1000) - 450 = 450 / 500 -> SGPA 9.00
    assert edit_data["result"]["required_marks"] == pytest.approx(450.0)
    assert edit_data["result"]["required_sgpa"] == pytest.approx(9.00)


def test_persistence_across_logout_relogin_and_new_device(app, client):
    """Saved planner targets persist across logout/re-login and new client sessions."""
    _create_and_login_student(client, "persist.planner@gurugramuniv.ac.in", "PassWord99!")

    client.post(
        "/planner/save",
        json={
            "current_marks_obtained": "710",
            "current_max_marks": "800",
            "target_cgpa": "9.10",
            "upcoming_max_marks": "400",
        },
    )

    # Logout and re-login on original client
    client.get("/auth/logout", follow_redirects=True)
    client.post(
        "/auth/login",
        data={"email": "persist.planner@gurugramuniv.ac.in", "password": "PassWord99!"},
        follow_redirects=True,
    )
    relogin_html = client.get("/planner/").get_data(as_text=True)
    assert 'value="710.0"' in relogin_html
    assert 'value="9.10"' in relogin_html
    assert 'value="400"' in relogin_html

    # Fresh test_client simulates a second browser/device
    second_device = app.test_client()
    second_device.post(
        "/auth/login",
        data={"email": "persist.planner@gurugramuniv.ac.in", "password": "PassWord99!"},
        follow_redirects=True,
    )
    second_html = second_device.get("/planner/").get_data(as_text=True)
    assert "Target Saved" in second_html
    assert 'value="710.0"' in second_html
    assert 'value="800"' in second_html
    assert 'value="9.10"' in second_html
    assert 'value="400"' in second_html


def test_user_isolation_between_students(client):
    """Different accounts have completely isolated saved planner targets."""
    user_a = _create_and_login_student(client, "student.a@gurugramuniv.ac.in", "PassStudentA1!")
    resp_a = client.post(
        "/planner/save",
        json={
            "current_marks_obtained": "600",
            "current_max_marks": "750",
            "target_cgpa": "8.40",
            "upcoming_max_marks": "450",
        },
    )
    assert resp_a.status_code == 200
    assert "600.0" in client.get("/planner/").get_data(as_text=True)

    # Switch account (logout Student A, register & login Student B)
    client.get("/auth/logout", follow_redirects=True)
    user_b = _create_and_login_student(client, "student.b@gurugramuniv.ac.in", "PassStudentB2!")

    # Before Student B saves anything, Student B must NOT see Student A's saved target
    initial_b_html = client.get("/planner/").get_data(as_text=True)
    assert "Not Saved Yet" in initial_b_html
    assert 'value="600.0"' not in initial_b_html

    resp_b = client.post(
        "/planner/save",
        json={
            "current_marks_obtained": "920",
            "current_max_marks": "1000",
            "target_cgpa": "9.40",
            "upcoming_max_marks": "600",
        },
    )
    assert resp_b.status_code == 200

    assert PlannerTarget.query.count() == 2
    assert float(PlannerTarget.query.filter_by(user_id=user_a.id).first().target_cgpa) == pytest.approx(8.40)
    assert float(PlannerTarget.query.filter_by(user_id=user_b.id).first().target_cgpa) == pytest.approx(9.40)

    html_b = client.get("/planner/").get_data(as_text=True)
    assert 'value="9.40"' in html_b and 'value="8.40"' not in html_b

    # Log back into Student A -> Student A still sees their original 8.40 target untouched
    client.get("/auth/logout", follow_redirects=True)
    client.post(
        "/auth/login",
        data={"email": "student.a@gurugramuniv.ac.in", "password": "PassStudentA1!"},
        follow_redirects=True,
    )
    html_a = client.get("/planner/").get_data(as_text=True)
    assert 'value="8.40"' in html_a and 'value="9.40"' not in html_a


def test_save_target_validation_and_guest_protection(client):
    """Invalid inputs return 400 without corrupting saved target; guests cannot save."""
    guest_resp = client.post(
        "/planner/save",
        json={
            "current_marks_obtained": "300",
            "current_max_marks": "400",
            "target_cgpa": "8.50",
            "upcoming_max_marks": "400",
        },
    )
    assert guest_resp.status_code in (302, 401)
    assert PlannerTarget.query.count() == 0

    user = _create_and_login_student(client, "validate.planner@gurugramuniv.ac.in")
    client.post(
        "/planner/save",
        json={
            "current_marks_obtained": "350",
            "current_max_marks": "400",
            "target_cgpa": "8.75",
            "upcoming_max_marks": "400",
        },
    )

    bad_resp = client.post(
        "/planner/save",
        json={
            "current_marks_obtained": "350",
            "current_max_marks": "400",
            "target_cgpa": "12.00",
            "upcoming_max_marks": "400",
        },
    )
    assert bad_resp.status_code == 400
    assert bad_resp.get_json()["success"] is False

    # Existing valid saved target stays intact
    saved = PlannerTarget.query.filter_by(user_id=user.id).first()
    assert float(saved.target_cgpa) == pytest.approx(8.75)
