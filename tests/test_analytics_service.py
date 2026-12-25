"""
Tests for Marks-Based Analytics Service and Chart Data Generation.
"""

from decimal import Decimal

from app.services.analytics_service import generate_analytics_data


class MockUser:
    def __init__(self, grading_scale="ugc_10", target_cgpa=9.0):
        self.grading_scale = grading_scale
        self.target_cgpa = target_cgpa


class MockSubject:
    def __init__(self, name, marks_obtained=None, grade="A+", max_marks=100, is_audit=False):
        self.course_name = name
        self.marks_obtained = Decimal(str(marks_obtained)) if marks_obtained is not None else None
        self.max_marks = Decimal(str(max_marks))
        self.grade_letter = grade
        self.is_audit = is_audit


class MockSemester:
    def __init__(self, sem_num, term, marks_obt, max_m, subjects):
        self.semester_number = sem_num
        self.academic_term = term
        self.total_marks_obtained = Decimal(str(marks_obt))
        self.total_max_marks = Decimal(str(max_m))
        self.total_credits = Decimal("0.00")
        self.total_grade_points = Decimal("0.00")
        self.sgpa = Decimal("0.00")
        self.subjects = subjects


def test_generate_analytics_empty():
    """Verify empty semester list returns safe zeroed metrics."""
    user = MockUser()
    data = generate_analytics_data([], user=user)
    assert data["summary"]["cgpa"] == Decimal("0.00")
    assert len(data["trend"]["labels"]) == 0
    assert data["distribution"]["total_courses"] == 0
    assert data["insights"]["momentum"] == 0.0


def test_generate_analytics_populated():
    """Verify populated semesters generate complete trend and distribution arrays."""
    user = MockUser(grading_scale="ugc_10", target_cgpa=9.0)
    sem1 = MockSemester(
        1, "Sem 1", 270.0, 300.0,
        [
            MockSubject("Math", 94.0, "O"),
            MockSubject("Physics", 84.0, "A+"),
            MockSubject("CS", 92.0, "O"),
        ],
    )
    sem2 = MockSemester(
        2, "Sem 2", 282.0, 300.0,
        [
            MockSubject("DSA", 96.0, "O"),
            MockSubject("DBMS", 97.0, "O"),
            MockSubject("Web", 89.0, "A+"),
        ],
    )
    data = generate_analytics_data([sem1, sem2], user=user)

    assert data["trend"]["labels"] == ["Sem 1", "Sem 2"]
    assert data["trend"]["sgpas"] == [9.0, 9.4]
    assert data["insights"]["momentum"] == 0.4
    assert data["insights"]["best_semester"]["sgpa"] == 9.4
    assert data["distribution"]["total_courses"] == 6
    assert "O" in data["distribution"]["labels"]
    assert "A+" in data["distribution"]["labels"]


def test_gurugram_scale_analytics_and_distribution():
    """Verify gurugram_10 scale resolves max_scale=10.0 and builds subjects_by_grade map."""
    user = MockUser(grading_scale="gurugram_10", target_cgpa=8.5)
    sem1 = MockSemester(
        1, "Semester 1", 270.0, 400.0,
        [
            MockSubject("Math 1", 92.0, "O"),
            MockSubject("Physics", 85.0, "A+"),
            MockSubject("C Programming", 65.0, "B+"),
            MockSubject("Workshop", 28.0, "F"),
        ],
    )
    data = generate_analytics_data([sem1], user=user)

    assert data["scale_max"] == 10.0
    assert data["distribution"]["passed_count"] == 3
    assert data["distribution"]["failed_count"] == 1
    assert data["distribution"]["pass_percentage"] == 75.0
    assert any(c["course_name"] == "Math 1" for c in data["distribution"]["subjects_by_grade"]["O"])
    assert any(c["course_name"] == "Workshop" for c in data["distribution"]["subjects_by_grade"]["F"])


def test_compute_semester_comparison():
    """Verify compute_semester_comparison calculates marks-based deltas and verdict correctly."""
    from app.services.analytics_service import compute_semester_comparison

    sem1 = MockSemester(
        1, "Semester 1", 160.0, 200.0,
        [
            MockSubject("Math 1", 80.0, "A+"),
            MockSubject("Physics", 80.0, "A+"),
        ],
    )
    sem2 = MockSemester(
        2, "Semester 2", 180.0, 200.0,
        [
            MockSubject("Math 2", 88.0, "A+"),
            MockSubject("DSA", 92.0, "O"),
        ],
    )
    comp = compute_semester_comparison(sem1, sem2)

    assert comp["sem1"]["sgpa"] == 8.0
    assert comp["sem2"]["sgpa"] == 9.0
    assert comp["delta"]["sgpa"] == 1.0
    assert "outperformed" in comp["verdict"]


def test_weak_subject_detection_and_ranking():
    """Verify weak subject detection separates failed from marginal and ranks weakest percentage first."""
    from app.services.analytics_service import detect_weak_subjects

    courses = [
        {"id": 1, "course_name": "Math", "course_code": "M101", "marks_obtained": 95.0, "max_marks": 100.0, "percentage": 95.0, "grade_letter": "O", "is_pass": True, "semester_number": 1, "semester_term": "Sem 1"},
        {"id": 2, "course_name": "Physics", "course_code": "P101", "marks_obtained": 48.0, "max_marks": 100.0, "percentage": 48.0, "grade_letter": "C", "is_pass": True, "semester_number": 1, "semester_term": "Sem 1"},
        {"id": 3, "course_name": "Chemistry", "course_code": "CH101", "marks_obtained": 25.0, "max_marks": 100.0, "percentage": 25.0, "grade_letter": "F", "is_pass": False, "semester_number": 1, "semester_term": "Sem 1"},
    ]

    weak = detect_weak_subjects(courses, scale_max=10.0)
    assert len(weak) == 2
    assert weak[0]["course_name"] == "Chemistry"
    assert weak[0]["is_failed"] is True
    assert weak[0]["severity"] == "critical"
    assert "reappear" in weak[0]["suggestion"].lower()

    assert weak[1]["course_name"] == "Physics"
    assert weak[1]["is_failed"] is False
    assert weak[1]["severity"] == "warning"


def test_grade_improvement_and_backlog_tracking():
    """Verify reappear and multi-attempt marks tracking across semesters."""
    from app.services.analytics_service import track_backlogs, track_grade_improvements

    class FullMockSubject:
        def __init__(self, name, code, grade, marks, max_m, is_pass=True):
            self.course_name = name
            self.course_code = code
            self.grade_letter = grade
            self.marks_obtained = Decimal(str(marks))
            self.max_marks = Decimal(str(max_m))
            self.is_pass = is_pass
            self.is_audit = False

    sem1 = MockSemester(1, "Sem 1", 120.0, 200.0, [
        FullMockSubject("DSA", "CS201", "F", 30.0, 100.0, is_pass=False),
        FullMockSubject("Math", "M101", "O", 90.0, 100.0, is_pass=True),
    ])
    sem2 = MockSemester(2, "Sem 2", 170.0, 200.0, [
        FullMockSubject("DSA", "CS201", "A+", 82.0, 100.0, is_pass=True),
        FullMockSubject("DBMS", "CS202", "A+", 88.0, 100.0, is_pass=True),
    ])

    improvements = track_grade_improvements([sem1, sem2])
    assert len(improvements) == 1
    assert improvements[0]["course_code"] == "CS201"
    assert improvements[0]["status"] == "Improved"
    assert improvements[0]["marks_diff"] == 52.0

    backlogs = track_backlogs([sem1, sem2])
    assert backlogs["total_count"] == 1
    assert backlogs["cleared_count"] == 1
    assert backlogs["pending_count"] == 0
    assert backlogs["records"][0]["is_cleared"] is True
    assert "Cleared in Semester 2" in backlogs["records"][0]["cleared_info"]


def test_cgpa_goal_tracker_mathematics():
    """Verify CGPA goal tracker marks-based formula and feasibility assessment."""
    from app.services.analytics_service import calculate_goal_tracker

    cgpa_data = {
        "cgpa": Decimal("8.23"),
        "cumulative_marks_obtained": Decimal("329.00"),
        "cumulative_max_marks": Decimal("400.00"),
    }

    # 1. Target 8.50 with 400 upcoming max marks -> (0.85 * 800 - 329) = 351 / 400 -> 8.78 -> Feasible
    res_feasible = calculate_goal_tracker(cgpa_data, target_cgpa=8.50, upcoming_max_marks=400.0, scale_max=10.0)
    assert res_feasible["required_sgpa"] == 8.78
    assert res_feasible["feasibility"] == "Feasible"

    # 2. Target 9.50 -> (0.95 * 800 - 329) = 431 / 400 = 10.78 -> Challenging / Impossible
    res_hard = calculate_goal_tracker(cgpa_data, target_cgpa=9.50, upcoming_max_marks=400.0, scale_max=10.0)
    assert res_hard["required_sgpa"] == 10.78
    assert res_hard["feasibility"] == "Challenging / Impossible"

    # 3. Target 5.50 -> (0.55 * 800 - 329) = 111 / 400 = 2.78 <= 4.0 -> Guaranteed
    res_guaranteed = calculate_goal_tracker(cgpa_data, target_cgpa=5.50, upcoming_max_marks=400.0, scale_max=10.0)
    assert res_guaranteed["required_sgpa"] == 2.78
    assert res_guaranteed["feasibility"] == "Guaranteed"


def test_yearwise_empty_and_zero_marks():
    """Verify empty records and 0 obtained marks return safe Year 1-4 structures without errors."""
    from app.services.analytics_service import calculate_yearwise_performance

    empty_yw = calculate_yearwise_performance([], scale_type="gurugram_10", scale_max=10.0)
    assert len(empty_yw["years"]) == 4
    assert empty_yw["active_years_count"] == 0
    assert empty_yw["best_year"] is None
    assert empty_yw["lowest_year"] is None
    assert empty_yw["insight"] is None

    sem1 = MockSemester(1, "Sem 1", 0.0, 200.0, [MockSubject("Workshop", 0.0, "F"), MockSubject("Lab", 0.0, "F")])
    zero_yw = calculate_yearwise_performance([sem1], scale_type="gurugram_10", scale_max=10.0)
    assert zero_yw["years"][0]["status"] == "Partially Completed"
    assert zero_yw["years"][0]["year_sgpa"] == 0.0
    assert zero_yw["years"][0]["cumulative_cgpa"] == 0.0


def test_yearwise_missing_semesters_and_marks_precision():
    """Verify missing semester handling and combined marks precision across academic years."""
    from app.services.analytics_service import calculate_yearwise_performance

    # Sem 1: 329 / 400 (8.23 SGPA)
    # Sem 2: Missing
    # Year 2: Sem 3 (300/400 = 7.50) + Sem 4 (350/500 = 7.00) -> Year 2 SGPA = 650/900 * 10 = 7.22
    # Cumulative CGPA after Year 2 = (329 + 300 + 350) / (400 + 400 + 500) * 10 = 979 / 1300 * 10 = 7.53
    sem1 = MockSemester(1, "Sem 1", 329.0, 400.0, [MockSubject("S1", 329.0, "A+", 400.0)])
    sem3 = MockSemester(3, "Sem 3", 300.0, 400.0, [MockSubject("S3", 300.0, "A", 400.0)])
    sem4 = MockSemester(4, "Sem 4", 350.0, 500.0, [MockSubject("S4", 350.0, "A", 500.0)])

    yw = calculate_yearwise_performance([sem1, sem3, sem4], scale_type="gurugram_10", scale_max=10.0)
    y1, y2, y3, y4 = yw["years"]

    assert y1["status"] == "Partially Completed"
    assert y1["year_sgpa"] == 8.23
    assert y1["cumulative_cgpa"] == 8.23

    assert y2["status"] == "Completed"
    assert y2["year_sgpa"] == 7.22
    assert y2["cumulative_cgpa"] == 7.53

    assert y3["status"] == "Not Recorded"
    assert y3["year_sgpa"] is None
    assert y4["status"] == "Not Recorded"

    assert yw["best_year"]["year_number"] == 1
    assert yw["lowest_year"]["year_number"] == 2
