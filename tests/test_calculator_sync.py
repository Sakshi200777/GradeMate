"""
Comprehensive marks-based calculation and cross-app synchronization tests for GradeMate.
Verifies:
- SGPA = (Semester Total Marks Obtained / Semester Maximum Total Marks) * 10
- CGPA = (Combined Total Marks Obtained / Combined Maximum Total Marks) * 10
- Zero reliance on credits or grade points (even if legacy credits are supplied)
- Save/update propagation across Calculator, Semesters, Dashboard, Reports, Planner, and Year-Wise CGPA.
"""

from decimal import Decimal

from app.models.semester import Semester
from app.models.subject import Subject
from app.models.user import User
from app.services.gpa_service import calculate_cgpa, calculate_sgpa, resolve_subject_marks


def _register_and_login(client, email="calc_verify@college.edu", name="Audit Student"):
    """Helper to register and sign in an isolated student account."""
    client.post(
        "/auth/register",
        data={
            "full_name": name,
            "email": email,
            "password": "Password123!",
        },
        follow_redirects=True,
    )
    return User.query.filter_by(email=email.lower()).first()


def test_mandatory_four_subject_marks_based_sgpa_case():
    """
    Verify Test Case A:
    Marks: 85, 92, 78, 74 (Max 100 each) -> 329 / 400
    Actual Percentage = 82.25%
    SGPA = (329 / 400) * 10 = 8.225 -> 8.23
    Legacy credits passed in input must be completely ignored.
    """
    subjects = [
        {"course_name": "Subject A", "course_code": "SUB101", "marks_obtained": 85, "max_marks": 100, "credits": 4.5},
        {"course_name": "Subject B", "course_code": "SUB102", "marks_obtained": 92, "max_marks": 100, "credits": 3.5},
        {"course_name": "Subject C", "course_code": "SUB103", "marks_obtained": 78, "max_marks": 100, "credits": 3.0},
        {"course_name": "Subject D", "course_code": "SUB104", "marks_obtained": 74, "max_marks": 100, "credits": 2.0},
    ]

    result = calculate_sgpa(subjects, scale_name="gurugram_10")

    assert result["total_marks_obtained"] == Decimal("329.00")
    assert result["total_max_marks"] == Decimal("400.00")
    assert result["marks_percentage"] == Decimal("82.25")
    assert result["sgpa"] == Decimal("8.23")
    assert result["total_credits"] == Decimal("0.00")
    assert result["total_grade_points"] == Decimal("0.00")


def test_calculator_api_dynamic_updates_and_rounding_consistency(client, app):
    """Verify /calculator/api/calculate computes exact marks-based SGPA & provisional CGPA ignoring credits."""
    _register_and_login(client)

    payload = {
        "scale": "gurugram_10",
        "semester_number": 1,
        "courses": [
            {"course_name": "Subject A", "course_code": "A101", "marks_obtained": 85, "max_marks": 100, "credits": 4.5},
            {"course_name": "Subject B", "course_code": "B102", "marks_obtained": 92, "max_marks": 100, "credits": 3.5},
            {"course_name": "Subject C", "course_code": "C103", "marks_obtained": 78, "max_marks": 100, "credits": 3.0},
            {"course_name": "Subject D", "course_code": "D104", "marks_obtained": 74, "max_marks": 100, "credits": 2.0},
        ],
    }

    resp = client.post("/calculator/api/calculate", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["sgpa"] == 8.23
    assert data["provisional_cgpa"] == 8.23
    assert data["total_marks_obtained"] == 329.0
    assert data["total_max_marks"] == 400.0
    assert data["marks_percentage"] == 82.25
    assert data["total_credits"] == 0.0

    # Dynamic change 1: update Subject D marks 74 -> 91 => total 346 / 400 = 86.50%, SGPA = 8.65
    payload["courses"][3]["marks_obtained"] = 91
    resp2 = client.post("/calculator/api/calculate", json=payload)
    data2 = resp2.get_json()
    assert data2["total_marks_obtained"] == 346.0
    assert data2["marks_percentage"] == 86.5
    assert data2["sgpa"] == 8.65

    # Dynamic change 2: changing credits field must NOT change SGPA at all
    payload["courses"][3]["marks_obtained"] = 74
    payload["courses"][3]["credits"] = 10.0
    resp3 = client.post("/calculator/api/calculate", json=payload)
    data3 = resp3.get_json()
    assert data3["sgpa"] == 8.23
    assert data3["total_credits"] == 0.0


def test_save_update_semester_and_cross_app_synchronization(client, app):
    """
    Save Semester 1 (271/400 -> 6.78), then update via /calculator/save to 329/400 (8.23),
    and verify synchronization across Semesters, Dashboard, Reports, Planner, and Year-Wise CGPA.
    """
    user = _register_and_login(client, email="sync_check@college.edu", name="Sakshi Test")

    resp_init = client.post(
        "/calculator/save",
        data={
            "semester_number": "1",
            "academic_term": "Semester 1",
            "course_name[]": ["a", "b", "c", "d"],
            "course_code[]": ["MATH101", "CSE101", "PPS201", "ADS102"],
            "marks_obtained[]": ["89", "90", "67", "25"],
            "max_marks[]": ["100", "100", "100", "100"],
            "grade_letter[]": ["A+", "O", "B+", "F"],
        },
        follow_redirects=True,
    )
    assert resp_init.status_code == 200

    sem1 = Semester.query.filter_by(user_id=user.id, semester_number=1).first()
    assert sem1 is not None
    assert sem1.sgpa == Decimal("6.78")
    assert sem1.marks_percentage == Decimal("67.75")

    # Update Semester 1 via calculator/save to 85, 92, 78, 74 -> 329 / 400 -> 82.25%, SGPA 8.23
    resp_upd = client.post(
        "/calculator/save",
        data={
            "semester_number": "1",
            "academic_term": "Semester 1",
            "course_name[]": ["a", "b", "c", "d"],
            "course_code[]": ["MATH101", "CSE101", "PPS201", "ADS102"],
            "marks_obtained[]": ["85", "92", "78", "74"],
            "max_marks[]": ["100", "100", "100", "100"],
            "grade_letter[]": ["P", "P", "P", "F"],
        },
        follow_redirects=True,
    )
    assert resp_upd.status_code == 200

    all_sem1 = Semester.query.filter_by(user_id=user.id, semester_number=1).all()
    assert len(all_sem1) == 1
    sem1_updated = all_sem1[0]
    assert sem1_updated.sgpa == Decimal("8.23")
    assert sem1_updated.total_credits == Decimal("0.00")
    assert sem1_updated.total_grade_points == Decimal("0.00")
    assert sem1_updated.total_marks_obtained == Decimal("329.00")
    assert sem1_updated.total_max_marks == Decimal("400.00")
    assert sem1_updated.marks_percentage == Decimal("82.25")
    assert sem1_updated.passed_count == 4
    assert sem1_updated.failed_count == 0

    calc_html = client.get("/calculator/").get_data(as_text=True)
    assert "8.23" in calc_html
    assert "82.25" in calc_html
    assert "Credit Points" not in calc_html

    sem_html = client.get("/semesters/").get_data(as_text=True)
    assert "8.23" in sem_html
    assert "82.25%" in sem_html
    assert "Credit Points" not in sem_html

    dash_html = client.get("/dashboard/").get_data(as_text=True)
    assert "8.23" in dash_html
    assert "82.25" in dash_html

    analytics_resp = client.get("/dashboard/api/analytics").get_json()
    assert float(analytics_resp["summary"]["cgpa"]) == 8.23

    reports_html = client.get("/reports/").get_data(as_text=True)
    assert "8.23" in reports_html

    planner_html = client.get("/planner/").get_data(as_text=True)
    assert "8.23" in planner_html

    yw_data = client.get("/calculator/api/yearwise?semesters=1").get_json()
    assert yw_data["custom_result"]["year_cgpa"] == 8.23


def test_duplicate_semesters_excluded_and_deleted_semester_updates_cgpa(client, app):
    """Verify calculate_cgpa deduplicates duplicate semester_number rows and excludes deleted semesters."""
    class MockSem:
        def __init__(self, num, obt, mx):
            self.semester_number = num
            self.academic_term = f"Semester {num}"
            self.total_marks_obtained = Decimal(str(obt))
            self.total_max_marks = Decimal(str(mx))
            self.total_credits = Decimal("0.00")
            self.total_grade_points = Decimal("0.00")
            self.sgpa = Decimal("0.00")
            self.subjects = []

    sem1_a = MockSem(1, 329.0, 400.0)
    sem1_dup = MockSem(1, 300.0, 400.0)
    res = calculate_cgpa([sem1_a, sem1_dup], scale_name="gurugram_10")
    assert res["semesters_count"] == 1
    assert res["cgpa"] == Decimal("8.23")

    # Test DB deletion excludes deleted semester from CGPA
    user = _register_and_login(client, email="delete_sync@college.edu", name="Delete Check")
    client.post(
        "/calculator/save",
        data={
            "semester_number": "1",
            "academic_term": "Semester 1",
            "course_name[]": ["Sub A"],
            "marks_obtained[]": ["85"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["A+"],
        },
        follow_redirects=True,
    )
    client.post(
        "/calculator/save",
        data={
            "semester_number": "2",
            "academic_term": "Semester 2",
            "course_name[]": ["Sub B"],
            "marks_obtained[]": ["55"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["B"],
        },
        follow_redirects=True,
    )

    sem2 = Semester.query.filter_by(user_id=user.id, semester_number=2).first()
    # Combined (85 + 55) / 200 * 10 = 7.00
    assert calculate_cgpa(Semester.query.filter_by(user_id=user.id).all())["cgpa"] == Decimal("7.00")

    client.post(f"/semesters/{sem2.id}/delete", follow_redirects=True)
    remaining = Semester.query.filter_by(user_id=user.id).all()
    assert len(remaining) == 1
    assert calculate_cgpa(remaining)["cgpa"] == Decimal("8.50")


def test_semester_records_marks_columns_code_matching_and_persistence(client, app):
    """
    Verify Semester Records displays clean 6-column marks table (without Credits/Grade Point/Credit Points),
    (semester_id, course_code) matching, and full persistence across logout/login.
    """
    user = _register_and_login(client, email="sem_marks_sync@college.edu", name="Marks Test Student")

    client.post(
        "/calculator/save",
        data={
            "semester_number": "1",
            "academic_term": "Semester 1",
            "course_code[]": ["MATH101", "CS102", "PHY101", "EE101"],
            "course_name[]": ["Mathematics", "Programming", "Physics", "Basic Electrical Engineering"],
            "marks_obtained[]": ["85", "78", "92", "74"],
            "max_marks[]": ["100", "100", "100", "100"],
            "grade_letter[]": ["A+", "A", "O", "A"],
        },
        follow_redirects=True,
    )

    sem1 = Semester.query.filter_by(user_id=user.id, semester_number=1).first()
    assert sem1 is not None
    original_math_id = Subject.query.filter_by(semester_id=sem1.id, course_code="MATH101").first().id

    m_obt, m_max = resolve_subject_marks(sem1, "math101", "Different Name")
    assert m_obt == Decimal("85.00")
    assert m_max == Decimal("100.00")

    sem_html = client.get("/semesters/").get_data(as_text=True)
    table_start = sem_html.index("sem-records-table")
    thead_end = sem_html.index("</thead>", table_start)
    thead_html = sem_html[table_start:thead_end]
    expected_headers = ["Course Code", "Course Name", "Marks Obtained", "Maximum Marks", "Percentage", "Result Status"]
    positions = [thead_html.index(h) for h in expected_headers]
    assert positions == sorted(positions)
    assert "Credits" not in thead_html
    assert "Grade Point" not in thead_html
    assert "Credit Points" not in thead_html

    # Update Semester 1 matching by (semester_id, course_code)
    client.post(
        "/calculator/save",
        data={
            "semester_number": "1",
            "academic_term": "Semester 1",
            "course_code[]": ["MATH101", "CS102", "PHY101", "EE101"],
            "course_name[]": ["Mathematics", "Programming", "Physics", "Basic Electrical Engineering"],
            "marks_obtained[]": ["95", "78", "92", "74"],
            "max_marks[]": ["100", "100", "100", "100"],
            "grade_letter[]": ["P", "P", "P", "P"],
        },
        follow_redirects=True,
    )
    updated_math = Subject.query.filter_by(semester_id=sem1.id, course_code="MATH101").first()
    assert updated_math.id == original_math_id
    assert updated_math.marks_obtained == Decimal("95.00")
    assert updated_math.grade_letter == "O"

    # Logout & log back in
    client.get("/auth/logout", follow_redirects=True)
    client.post(
        "/auth/login",
        data={"email": "sem_marks_sync@college.edu", "password": "Password123!"},
        follow_redirects=True,
    )

    calc_api_sem1 = client.get("/calculator/api/semester/1").get_json()
    math_api = next(s for s in calc_api_sem1["subjects"] if s["course_code"] == "MATH101")
    assert math_api["marks_obtained"] == 95.0 and math_api["max_marks"] == 100.0
