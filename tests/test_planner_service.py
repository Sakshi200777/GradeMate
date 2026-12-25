"""
Tests for Marks-Based What-If Academic Planner Service.
"""

from app.services.planner_service import calculate_required_sgpa


def test_planner_feasible():
    """Verify feasible target calculates required marks and SGPA accurately."""
    # Current: 240 / 300 marks (CGPA 8.00)
    # Target: 8.50 CGPA, Upcoming max marks: 100
    # Total max = 400 -> Required total marks = (8.50 / 10) * 400 = 340
    # Required upcoming marks = 340 - 240 = 100 / 100 -> Required SGPA = 10.00
    res = calculate_required_sgpa(
        current_marks_obtained=240,
        current_max_marks=300,
        target_cgpa=8.50,
        upcoming_max_marks=100,
        scale_name="ugc_10",
    )
    assert res["status"] == "feasible"
    assert res["required_sgpa"] == 10.00
    assert res["required_marks"] == 100.0
    assert res["status_label"] == "Target Achievable"


def test_planner_impossible():
    """Verify impossible target triggers impossible status when exceeding upcoming max marks."""
    res = calculate_required_sgpa(
        current_marks_obtained=210,
        current_max_marks=300,
        target_cgpa=9.50,
        upcoming_max_marks=100,
        scale_name="ugc_10",
    )
    assert res["status"] == "impossible"
    assert "Target Not Achievable" in res["message"]
    assert res["status_label"] == "Target Not Achievable"
    assert res["required_sgpa"] > 10.0


def test_planner_guaranteed():
    """Verify already secured target reports guaranteed status."""
    res = calculate_required_sgpa(
        current_marks_obtained=360,
        current_max_marks=400,
        target_cgpa=7.00,
        upcoming_max_marks=100,
        scale_name="ugc_10",
    )
    assert res["status"] == "guaranteed"
    assert "Target already achieved" in res["message"]
    assert res["status_label"] == "Target Already Achieved"
    assert res["required_sgpa"] >= 0.0


def test_planner_marks_based_cases():
    """Verify marks-based targets around 329/400 across 400 upcoming max marks."""
    # 1. Impossible target 9.50 -> (0.95 * 800) - 329 = 431 > 400 -> 10.78
    res1 = calculate_required_sgpa(
        current_marks_obtained=329,
        current_max_marks=400,
        target_cgpa=9.50,
        upcoming_max_marks=400,
        scale_name="gurugram_10",
    )
    assert res1["status"] == "impossible"
    assert res1["required_sgpa"] == 10.78

    # 2. Current CGPA 8.23 >= target 8.00 -> guaranteed (requires 311/400 = 7.78)
    res2 = calculate_required_sgpa(
        current_marks_obtained=329,
        current_max_marks=400,
        target_cgpa=8.00,
        upcoming_max_marks=400,
        scale_name="gurugram_10",
    )
    assert res2["status"] == "guaranteed"
    assert res2["required_sgpa"] == 7.78

    # 3. Feasible target 8.50 -> (0.85 * 800) - 329 = 351 / 400 = 8.78
    res3 = calculate_required_sgpa(
        current_marks_obtained=329,
        current_max_marks=400,
        target_cgpa=8.50,
        upcoming_max_marks=400,
        scale_name="gurugram_10",
    )
    assert res3["status"] == "feasible"
    assert res3["required_sgpa"] == 8.78


def test_planner_never_negative_sgpa():
    """Verify raw negative required SGPA is clamped to 0.00."""
    res = calculate_required_sgpa(
        current_marks_obtained=360,
        current_max_marks=400,
        target_cgpa=4.00,
        upcoming_max_marks=400,
        scale_name="gurugram_10",
    )
    assert res["status"] == "guaranteed"
    assert res["required_sgpa"] == 0.00
