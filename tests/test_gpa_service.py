"""
Tests for Exact Decimal GPA, SGPA, Marks-to-Grade, and Percentage Calculation Services.
Fully verifies official Gurugram University CBCS rules and mathematical precision.
"""

from decimal import Decimal

from app.services.gpa_service import (
    calculate_cgpa,
    calculate_custom_yearwise_cgpa,
    calculate_sgpa,
)
from app.services.grading_service import (
    calculate_grade_from_marks,
    calculate_grade_from_percentage,
    convert_cgpa_to_percentage,
    get_grade_point,
    get_grading_scale,
)


def test_gurugram_university_grade_boundaries():
    """Verify all official Gurugram University CBCS grade percentage intervals."""
    scale = "gurugram_10"
    # O: 90 - 100% (10 GP, Pass)
    res_o = calculate_grade_from_percentage(Decimal("95.00"), scale)
    assert res_o["grade_letter"] == "O"
    assert res_o["grade_point"] == Decimal("10.00")
    assert res_o["is_pass"] is True

    # A+: 80 - 89.99% (9 GP, Pass)
    res_ap = calculate_grade_from_percentage(Decimal("85.50"), scale)
    assert res_ap["grade_letter"] == "A+"
    assert res_ap["grade_point"] == Decimal("9.00")
    assert res_ap["is_pass"] is True

    # A: 70 - 79.99% (8 GP, Pass)
    res_a = calculate_grade_from_percentage(Decimal("72.00"), scale)
    assert res_a["grade_letter"] == "A"
    assert res_a["grade_point"] == Decimal("8.00")
    assert res_a["is_pass"] is True

    # B+: 60 - 69.99% (7 GP, Pass)
    res_bp = calculate_grade_from_percentage(Decimal("64.25"), scale)
    assert res_bp["grade_letter"] == "B+"
    assert res_bp["grade_point"] == Decimal("7.00")
    assert res_bp["is_pass"] is True

    # B: 50 - 59.99% (6 GP, Pass)
    res_b = calculate_grade_from_percentage(Decimal("55.00"), scale)
    assert res_b["grade_letter"] == "B"
    assert res_b["grade_point"] == Decimal("6.00")
    assert res_b["is_pass"] is True

    # C: 45 - 49.99% (5 GP, Pass)
    res_c = calculate_grade_from_percentage(Decimal("47.00"), scale)
    assert res_c["grade_letter"] == "C"
    assert res_c["grade_point"] == Decimal("5.00")
    assert res_c["is_pass"] is True

    # P: 40 - 44.99% (4 GP, Pass)
    res_p = calculate_grade_from_percentage(Decimal("41.00"), scale)
    assert res_p["grade_letter"] == "P"
    assert res_p["grade_point"] == Decimal("4.00")
    assert res_p["is_pass"] is True

    # F: <40% (0 GP, Fail)
    res_f = calculate_grade_from_percentage(Decimal("38.50"), scale)
    assert res_f["grade_letter"] == "F"
    assert res_f["grade_point"] == Decimal("0.00")
    assert res_f["is_pass"] is False


def test_user_exact_five_course_example():
    """
    Verify 5-subject marks-based SGPA calculation (ignoring any old credits):
    85 + 92 + 78 + 88 + 80 = 423 / 500 -> 84.60%, SGPA = 8.46
    """
    subjects = [
        {"course_name": "Mathematics", "marks_obtained": 85, "max_marks": 100, "credits": 4.0},
        {"course_name": "Python", "marks_obtained": 92, "max_marks": 100, "credits": 4.0},
        {"course_name": "DBMS", "marks_obtained": 78, "max_marks": 100, "credits": 3.0},
        {"course_name": "Operating Systems", "marks_obtained": 88, "max_marks": 100, "credits": 3.0},
        {"course_name": "Computer Networks", "marks_obtained": 80, "max_marks": 100, "credits": 3.0},
    ]

    result = calculate_sgpa(subjects, scale_name="gurugram_10")
    assert result["total_credits"] == Decimal("0.00")
    assert result["total_grade_points"] == Decimal("0.00")
    assert result["total_marks_obtained"] == Decimal("423.00")
    assert result["total_max_marks"] == Decimal("500.00")
    assert result["marks_percentage"] == Decimal("84.60")
    assert result["sgpa"] == Decimal("8.46")
    assert result["passed_count"] == 5
    assert result["failed_count"] == 0
    assert result["overall_grade"] == "A+"
    assert "Passed" in result["overall_status"]


def test_varying_maximum_marks_and_credits():
    """Verify Test Case D: courses with varying maximum marks (50, 75, 100); credits ignored."""
    subjects = [
        {"course_name": "Lab Practical", "marks_obtained": 45, "max_marks": 50, "credits": 2.0},
        {"course_name": "Project Viva", "marks_obtained": 62, "max_marks": 75, "credits": 3.0},
        {"course_name": "Theory Paper", "marks_obtained": 71, "max_marks": 100, "credits": 4.0},
    ]

    result = calculate_sgpa(subjects, scale_name="gurugram_10")
    assert result["total_credits"] == Decimal("0.00")
    assert result["total_marks_obtained"] == Decimal("178.00")
    assert result["total_max_marks"] == Decimal("225.00")
    # 178 / 225 * 100 = 79.111... -> 79.11% ; SGPA = 7.91
    assert result["marks_percentage"] == Decimal("79.11")
    assert result["sgpa"] == Decimal("7.91")


def test_failed_subject_handling():
    """
    Verify Test Case F: failed subjects are included by actual marks in SGPA
    and never receive credits/grade points.
    """
    subjects = [
        {"course_name": "Maths Pass", "marks_obtained": 82, "max_marks": 100, "credits": 4.0},
        {"course_name": "Physics Fail", "marks_obtained": 25, "max_marks": 100, "credits": 4.0},
    ]

    result = calculate_sgpa(subjects, scale_name="gurugram_10")
    assert result["total_credits"] == Decimal("0.00")
    assert result["total_grade_points"] == Decimal("0.00")
    assert result["total_marks_obtained"] == Decimal("107.00")
    assert result["total_max_marks"] == Decimal("200.00")
    assert result["marks_percentage"] == Decimal("53.50")
    assert result["sgpa"] == Decimal("5.35")
    assert result["passed_count"] == 1
    assert result["failed_count"] == 1
    assert "Reappear" in result["overall_status"]
    assert result["subjects"][1]["is_pass"] is False
    assert result["subjects"][1]["grade_letter"] == "F"


def test_cgpa_across_multiple_semesters():
    """
    Verify Test Case E: CGPA across semesters with different max total marks
    uses combined marks (Obtained / Max) * 10, never average of rounded SGPAs.
    """
    class MockSemesterRecord:
        def __init__(self, sem_num, term, marks_obt, max_m, passed=5, failed=0):
            self.semester_number = sem_num
            self.academic_term = term
            self.total_credits = Decimal("99.00")  # Must be ignored!
            self.total_grade_points = Decimal("999.00")  # Must be ignored!
            self.sgpa = Decimal("0.00")
            self.total_marks_obtained = Decimal(str(marks_obt))
            self.total_max_marks = Decimal(str(max_m))
            self.passed_count = passed
            self.failed_count = failed
            self.subjects = []

    semesters = [
        MockSemesterRecord(1, "Sem 1", 430.0, 500.0, 5, 0),
        MockSemesterRecord(2, "Sem 2", 390.0, 500.0, 5, 0),
        MockSemesterRecord(3, "Sem 3", 220.0, 250.0, 3, 0),
    ]

    cgpa_data = calculate_cgpa(semesters, scale_name="gurugram_10")
    # Combined marks = 430 + 390 + 220 = 1040 / 1250 = 83.20% -> CGPA = 8.32
    assert cgpa_data["total_credits"] == Decimal("0.00")
    assert cgpa_data["total_grade_points"] == Decimal("0.00")
    assert cgpa_data["cumulative_marks_obtained"] == Decimal("1040.00")
    assert cgpa_data["cumulative_max_marks"] == Decimal("1250.00")
    assert cgpa_data["cumulative_marks_percentage"] == Decimal("83.20")
    assert cgpa_data["cgpa"] == Decimal("8.32")
    assert cgpa_data["cumulative_passed_count"] == 13
    assert cgpa_data["cumulative_failed_count"] == 0


def test_mandatory_marks_based_cases_a_through_g():
    """Verify Mandatory Test Cases A, B, C, and G explicitly."""
    # Test A: 329 / 400 -> 82.25%, SGPA = 8.23, 1-semester CGPA = 8.23
    res_a = calculate_sgpa([
        {"course_name": "S1", "marks_obtained": 85, "max_marks": 100},
        {"course_name": "S2", "marks_obtained": 92, "max_marks": 100},
        {"course_name": "S3", "marks_obtained": 78, "max_marks": 100},
        {"course_name": "S4", "marks_obtained": 74, "max_marks": 100},
    ])
    assert res_a["total_marks_obtained"] == Decimal("329.00")
    assert res_a["total_max_marks"] == Decimal("400.00")
    assert res_a["marks_percentage"] == Decimal("82.25")
    assert res_a["sgpa"] == Decimal("8.23")

    class SemMock:
        def __init__(self, num, obt, mx):
            self.semester_number = num
            self.academic_term = f"Sem {num}"
            self.total_marks_obtained = Decimal(str(obt))
            self.total_max_marks = Decimal(str(mx))
            self.total_credits = Decimal("20.00")
            self.subjects = []

    cgpa_a = calculate_cgpa([SemMock(1, 329, 400)])
    assert cgpa_a["cgpa"] == Decimal("8.23")

    # Test B: Sem 1 329/400, Sem 2 300/400 -> 629/800 = 78.625 -> 78.63%, CGPA = 7.86
    cgpa_b = calculate_cgpa([SemMock(1, 329, 400), SemMock(2, 300, 400)])
    assert cgpa_b["cumulative_marks_obtained"] == Decimal("629.00")
    assert cgpa_b["cumulative_max_marks"] == Decimal("800.00")
    assert cgpa_b["cumulative_marks_percentage"] == Decimal("78.63")
    assert cgpa_b["cgpa"] == Decimal("7.86")

    # Test C: 0 obtained marks -> 0.00 SGPA, no error
    res_c = calculate_sgpa([
        {"course_name": "S1", "marks_obtained": 0, "max_marks": 100},
        {"course_name": "S2", "marks_obtained": 0, "max_marks": 100},
    ])
    assert res_c["marks_percentage"] == Decimal("0.00")
    assert res_c["sgpa"] == Decimal("0.00")

    # Test G: missing, null, or old credit values never crash and are ignored
    res_g = calculate_sgpa([
        {"course_name": "S1", "marks_obtained": 80, "max_marks": 100, "credits": None},
        {"course_name": "S2", "marks_obtained": 90, "max_marks": 100},
        {"course_name": "S3", "marks_obtained": 70, "max_marks": 100, "credits": 4.5},
    ])
    assert res_g["total_marks_obtained"] == Decimal("240.00")
    assert res_g["total_max_marks"] == Decimal("300.00")
    assert res_g["sgpa"] == Decimal("8.00")


def test_input_validation_clamping():
    """Verify negative marks and marks exceeding maximum are safely clamped without throwing exceptions."""
    # Negative marks clamped to 0
    res_neg = calculate_grade_from_marks(-15, 100, "gurugram_10")
    assert res_neg["marks_obtained"] == Decimal("0.00")
    assert res_neg["grade_letter"] == "F"

    # Excessive marks clamped to max
    res_exc = calculate_grade_from_marks(120, 100, "gurugram_10")
    assert res_exc["marks_obtained"] == Decimal("100.00")
    assert res_exc["grade_letter"] == "O"

    # Invalid max marks fallback to 100
    res_zero_max = calculate_grade_from_marks(80, 0, "gurugram_10")
    assert res_zero_max["max_marks"] == Decimal("100.00")
    assert res_zero_max["percentage"] == Decimal("80.00")


def test_empty_records_safeguard():
    """Verify empty inputs return safe zeroed metrics without ZeroDivisionError."""
    empty_sgpa = calculate_sgpa([], scale_name="gurugram_10")
    assert empty_sgpa["sgpa"] == Decimal("0.00")
    assert empty_sgpa["total_credits"] == Decimal("0.00")
    assert empty_sgpa["marks_percentage"] == Decimal("0.00")

    empty_cgpa = calculate_cgpa([], scale_name="gurugram_10")
    assert empty_cgpa["cgpa"] == Decimal("0.00")
    assert empty_cgpa["total_credits"] == Decimal("0.00")
    assert empty_cgpa["cumulative_marks_percentage"] == Decimal("0.00")


def test_official_percentage_conversion_formula():
    """Verify Gurugram University official conversion: Percentage = CGPA * 10.0."""
    assert convert_cgpa_to_percentage(Decimal("9.06"), "gurugram_10") == Decimal("90.60")
    assert convert_cgpa_to_percentage(Decimal("6.73"), "gurugram_10") == Decimal("67.30")
    assert convert_cgpa_to_percentage(Decimal("10.00"), "gurugram_10") == Decimal("100.00")
    assert convert_cgpa_to_percentage(Decimal("0.00"), "gurugram_10") == Decimal("0.00")


def test_user_semester_1_marks_exact_271_400():
    """
    Verify exact marks-based calculation for 271/400 (ignores credits completely):
    Total Marks = 271 / 400 -> 67.75%, SGPA = 6.78
    """
    subjects = [
        {"course_code": "MATH101", "course_name": "MATH101", "credits": 4.5, "marks_obtained": 89.0, "max_marks": 100},
        {"course_code": "cse101", "course_name": "cse101", "credits": 3.5, "marks_obtained": 90.0, "max_marks": 100},
        {"course_code": "pps201", "course_name": "pps201", "credits": 3.0, "marks_obtained": 67.0, "max_marks": 100},
        {"course_code": "ads102", "course_name": "ads102", "credits": 2.0, "marks_obtained": 25.0, "max_marks": 100},
    ]

    calc = calculate_sgpa(subjects, scale_name="gurugram_10")

    assert calc["total_credits"] == Decimal("0.00")
    assert calc["total_grade_points"] == Decimal("0.00")
    assert calc["total_marks_obtained"] == Decimal("271.00")
    assert calc["total_max_marks"] == Decimal("400.00")
    assert calc["marks_percentage"] == Decimal("67.75")
    assert calc["sgpa"] == Decimal("6.78")
    assert calc["passed_count"] == 3
    assert calc["failed_count"] == 1


def test_grade_threshold_exact_boundaries():
    """
    Test boundary values immediately below, at, and above every configured threshold
    on Gurugram University 10-point scale:
    O (>= 90), A+ (>= 80), A (>= 70), B+ (>= 60), B (>= 50), C (>= 45), P (>= 40), F (< 40).
    """
    scale = "gurugram_10"
    # O threshold: 90.00%
    assert calculate_grade_from_percentage(Decimal("100.00"), scale)["grade_letter"] == "O"
    assert calculate_grade_from_percentage(Decimal("90.00"), scale)["grade_letter"] == "O"
    assert calculate_grade_from_percentage(Decimal("89.99"), scale)["grade_letter"] == "A+"

    # A+ threshold: 80.00%
    assert calculate_grade_from_percentage(Decimal("80.00"), scale)["grade_letter"] == "A+"
    assert calculate_grade_from_percentage(Decimal("79.99"), scale)["grade_letter"] == "A"

    # A threshold: 70.00%
    assert calculate_grade_from_percentage(Decimal("70.00"), scale)["grade_letter"] == "A"
    assert calculate_grade_from_percentage(Decimal("69.99"), scale)["grade_letter"] == "B+"

    # B+ threshold: 60.00%
    assert calculate_grade_from_percentage(Decimal("60.00"), scale)["grade_letter"] == "B+"
    assert calculate_grade_from_percentage(Decimal("59.99"), scale)["grade_letter"] == "B"

    # B threshold: 50.00%
    assert calculate_grade_from_percentage(Decimal("50.00"), scale)["grade_letter"] == "B"
    assert calculate_grade_from_percentage(Decimal("49.99"), scale)["grade_letter"] == "C"

    # C threshold: 45.00%
    assert calculate_grade_from_percentage(Decimal("45.00"), scale)["grade_letter"] == "C"
    assert calculate_grade_from_percentage(Decimal("44.99"), scale)["grade_letter"] == "P"

    # P passing threshold: 40.00%
    res_pass_boundary = calculate_grade_from_percentage(Decimal("40.00"), scale)
    assert res_pass_boundary["grade_letter"] == "P"
    assert res_pass_boundary["grade_point"] == Decimal("4.00")
    assert res_pass_boundary["is_pass"] is True

    # F fail threshold: 39.99%
    res_fail_boundary = calculate_grade_from_percentage(Decimal("39.99"), scale)
    assert res_fail_boundary["grade_letter"] == "F"
    assert res_fail_boundary["grade_point"] == Decimal("0.00")
    assert res_fail_boundary["is_pass"] is False


def test_o_and_o_plus_not_the_same():
    """Verify system strictly distinguishes O and O+; does not assume they are the same."""
    scale = "gurugram_10"
    # O exists on Gurugram scale with 10.0 points
    assert get_grade_point(scale, "O") == Decimal("10.00")
    # O+ does not exist on Gurugram scale; must return 0.00, not fall back to O
    assert get_grade_point(scale, "O+") == Decimal("0.00")


def test_unverified_scale_conversion_returns_none():
    """Verify unverified scales (US 4.0) transparently flag conversion formula as unverified."""
    from app.services.grading_service import get_conversion_metadata

    assert convert_cgpa_to_percentage(Decimal("3.80"), "us_4") is None
    meta_us = get_conversion_metadata("us_4")
    assert meta_us["is_verified"] is False
    assert meta_us["display_status"] == "Conversion formula not verified"

    meta_gu = get_conversion_metadata("gurugram_10")
    assert meta_gu["is_verified"] is True
    assert "Gurugram University" in meta_gu["authority"]


def test_calculate_yearwise_cgpa_summary_marks_based_and_dedup():
    """
    Verify calculate_yearwise_cgpa_summary handles varying semester max marks,
    missing semesters, percentage conversion rules, and duplicate semester prevention.
    """
    from app.services.gpa_service import calculate_yearwise_cgpa_summary

    class MockSem:
        def __init__(self, sem_num, obt, mx):
            self.semester_number = sem_num
            self.academic_term = f"Semester {sem_num}"
            self.total_marks_obtained = Decimal(str(obt))
            self.total_max_marks = Decimal(str(mx))
            self.total_credits = Decimal("99.0")
            self.sgpa = Decimal("0.00")
            self.subjects = []

    # Sem 1: 329 / 400 -> 8.23 SGPA
    # Sem 2: 300 / 400 -> 7.50 SGPA
    # Year 1 CGPA = (329 + 300) / (400 + 400) * 10 = 629 / 800 * 10 = 7.8625 -> 7.86
    sem1 = MockSem(1, 329.0, 400.0)
    sem1_dup = MockSem(1, 329.0, 400.0)
    sem2 = MockSem(2, 300.0, 400.0)

    # Sem 3 only (Sem 4 missing -> Second Year must be Pending)
    sem3 = MockSem(3, 400.0, 500.0)

    summary = calculate_yearwise_cgpa_summary([sem1, sem1_dup, sem2, sem3], scale_name="gurugram_10")

    y1, y2, y3, y4 = summary["years"]
    assert y1["is_complete"] is True
    assert y1["status"] == "Completed"
    assert y1["total_marks_obtained"] == 629.0
    assert y1["total_max_marks"] == 800.0
    assert y1["year_cgpa"] == 7.86
    assert y1["year_percentage"] == 78.63

    assert y2["is_complete"] is False
    assert y2["status"] == "Pending"
    assert y2["year_cgpa"] is None
    assert y2["sem1"]["sgpa"] == 8.00
    assert y2["sem2"]["is_recorded"] is False
    assert y2["message"] == "Semester data is incomplete. Please add both semesters to calculate Year-Wise Estimated CGPA."

    assert y3["status"] == "Pending"
    assert y4["status"] == "Pending"
    assert summary["completed_count"] == 1


def test_calculate_custom_yearwise_cgpa():
    """Verify selectable/custom Year-Wise CGPA uses combined marks, deduplication, and missing records."""
    class MockSem:
        def __init__(self, sem_num, obt, mx):
            self.id = sem_num * 10
            self.semester_number = sem_num
            self.academic_term = f"Semester {sem_num}"
            self.total_marks_obtained = Decimal(str(obt))
            self.total_max_marks = Decimal(str(mx))
            self.total_credits = Decimal("0.0")
            self.sgpa = Decimal("0.0")
            self.subjects = []

    sem1 = MockSem(1, 329.0, 400.0)
    sem2 = MockSem(2, 300.0, 400.0)
    sem3 = MockSem(3, 395.0, 500.0)

    # First Year with duplicate semester number in selection [1, 2, 1] -> deduplicated cleanly
    res_y1 = calculate_custom_yearwise_cgpa([sem1, sem2, sem3], [1, 2, 1], scale_name="gurugram_10")
    assert res_y1["is_complete"] is True
    assert res_y1["status"] == "Completed"
    assert res_y1["academic_year"] == "First Year"
    assert res_y1["selected_semesters"] == [1, 2]
    assert res_y1["total_marks_obtained"] == 629.0
    assert res_y1["total_max_marks"] == 800.0
    assert res_y1["year_cgpa"] == 7.86
    assert res_y1["year_percentage"] == 78.63
    assert "(629 / 800)" in res_y1["formula_breakdown"]

    # Custom selection [1, 3] -> (329 + 395) / (400 + 500) * 10 = 724 / 900 * 10 = 8.04
    res_custom = calculate_custom_yearwise_cgpa([sem1, sem2, sem3], [3, 1], scale_name="gurugram_10")
    assert res_custom["is_complete"] is True
    assert res_custom["academic_year"] == "Custom Semester Selection"
    assert res_custom["selected_semesters"] == [1, 3]
    assert res_custom["year_cgpa"] == 8.04

    # Missing semester [3, 4] -> Sem 4 not recorded -> Semester Data Missing
    res_missing = calculate_custom_yearwise_cgpa([sem1, sem2, sem3], [3, 4], scale_name="gurugram_10")
    assert res_missing["is_complete"] is False
    assert res_missing["status"] == "Semester Data Missing"
    assert res_missing["year_cgpa"] is None
    assert res_missing["missing_semesters"] == [4]
    assert "Semester 4" in res_missing["message"]



