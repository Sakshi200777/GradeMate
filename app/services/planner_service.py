"""
What-If Target Planner Service (Credit-Free Percentage-Based Method).
Determines exact required upcoming marks, actual percentage, and Estimated SGPA
to achieve a target Estimated CGPA without using credits or quality points.

Formula:
- Target Marks Needed = (Target CGPA / Scale Max) * (Current Max Marks + Upcoming Max Marks) - Current Obtained Marks
- Required Estimated SGPA = (Required Upcoming Marks / Upcoming Max Marks) * Scale Max
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.services.grading_service import get_scale_max

TWO_PLACES = Decimal("0.01")
ESTIMATED_DISCLAIMER = (
    "Estimated academic performance calculated using percentage-based equal weightage. "
    "Official university SGPA/CGPA may follow different rules."
)


def to_decimal(val: Any) -> Decimal:
    """Safely converts to Decimal."""
    if val is None or val == "":
        return Decimal("0.00")
    if isinstance(val, Decimal):
        return val
    try:
        return Decimal(str(val))
    except Exception:
        return Decimal("0.00")


def calculate_required_sgpa(
    current_cgpa: Any = 0,
    current_marks_obtained: Any = None,
    current_max_marks: Any = None,
    target_cgpa: Any = 8.5,
    upcoming_max_marks: Any = 400,
    scale_name: str = "gurugram_10",
    # Ignored legacy optional kwargs kept only so old callers do not crash with TypeError
    current_credits: Any = None,
    upcoming_credits: Any = None,
    current_quality_points: Any = None,
) -> dict:
    """
    Computes required upcoming marks, actual percentage, and SGPA using ONLY
    obtained marks and maximum marks (never credits or grade points).
    """
    max_scale = to_decimal(get_scale_max(scale_name))
    if max_scale <= Decimal("0.00"):
        max_scale = Decimal("10.00")

    target = to_decimal(target_cgpa)
    up_max = to_decimal(upcoming_max_marks)

    if up_max <= Decimal("0.00"):
        return {
            "status": "invalid",
            "status_label": "Invalid Input",
            "message": "Upcoming semester maximum marks must be greater than zero.",
            "required_sgpa": None,
            "required_marks": None,
            "required_percentage": None,
            "target_cgpa": float(target),
            "current_cgpa": float(to_decimal(current_cgpa)),
            "current_marks_obtained": float(to_decimal(current_marks_obtained)),
            "current_max_marks": float(to_decimal(current_max_marks)),
            "upcoming_max_marks": float(up_max),
            "max_scale": float(max_scale),
            "disclaimer": ESTIMATED_DISCLAIMER,
        }

    curr_max = to_decimal(current_max_marks)
    curr_obt = to_decimal(current_marks_obtained)
    if curr_max > Decimal("0.00"):
        cgpa_curr = ((curr_obt / curr_max) * max_scale).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    else:
        cgpa_curr = Decimal("0.00")
        curr_obt = Decimal("0.00")
        curr_max = Decimal("0.00")

    total_projected_max = curr_max + up_max
    required_total_marks = (target / max_scale) * total_projected_max
    required_upcoming_marks = required_total_marks - curr_obt

    raw_required_sgpa = ((required_upcoming_marks / up_max) * max_scale).quantize(
        TWO_PLACES, rounding=ROUND_HALF_UP
    )
    raw_required_pct = ((required_upcoming_marks / up_max) * Decimal("100.00")).quantize(
        TWO_PLACES, rounding=ROUND_HALF_UP
    )
    req_marks_rounded = required_upcoming_marks.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)

    if raw_required_sgpa > max_scale:
        status = "impossible"
        status_label = "Target Not Achievable"
        display_sgpa = float(raw_required_sgpa)
        display_marks = float(req_marks_rounded)
        display_pct = float(raw_required_pct)
        message = (
            f"Target Not Achievable within one semester on a {max_scale:.1f}-point scale. "
            f"To reach a {target:.2f} Estimated CGPA, you would need {req_marks_rounded:.1f}/{up_max:.0f} marks "
            f"({raw_required_pct:.2f}%, Estimated SGPA {raw_required_sgpa:.2f}), which exceeds {max_scale:.2f}."
        )
    elif cgpa_curr >= target and curr_max > Decimal("0.00"):
        status = "guaranteed"
        status_label = "Target Already Achieved"
        display_sgpa = float(max(Decimal("0.00"), raw_required_sgpa))
        display_marks = float(max(Decimal("0.00"), req_marks_rounded))
        display_pct = float(max(Decimal("0.00"), raw_required_pct))
        message = (
            f"Target already achieved! Your current Estimated CGPA ({cgpa_curr:.2f}) meets or exceeds your "
            f"target of {target:.2f}. Maintaining at least {display_marks:.1f}/{up_max:.0f} marks ({display_pct:.2f}%) "
            f"in the upcoming semester secures this goal."
        )
    elif raw_required_sgpa <= Decimal("0.00"):
        status = "guaranteed"
        status_label = "Target Already Achieved"
        display_sgpa = 0.00
        display_marks = 0.00
        display_pct = 0.00
        message = (
            f"Target already secured! Your cumulative percentage already guarantees an Estimated CGPA "
            f"at or above {target:.2f}."
        )
    else:
        status = "feasible"
        status_label = "Target Achievable"
        display_sgpa = float(raw_required_sgpa)
        display_marks = float(req_marks_rounded)
        display_pct = float(raw_required_pct)
        message = (
            f"Target Achievable! Score {req_marks_rounded:.1f} / {up_max:.0f} marks ({raw_required_pct:.2f}%, "
            f"Estimated SGPA {raw_required_sgpa:.2f}) in your upcoming semester to reach {target:.2f} Estimated CGPA."
        )

    return {
        "status": status,
        "status_label": status_label,
        "message": message,
        "required_sgpa": display_sgpa,
        "raw_required_sgpa": float(raw_required_sgpa),
        "required_marks": display_marks,
        "required_percentage": display_pct,
        "target_cgpa": float(target),
        "current_cgpa": float(cgpa_curr),
        "current_marks_obtained": float(curr_obt.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)),
        "current_max_marks": float(curr_max.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)),
        "upcoming_max_marks": float(up_max),
        "max_scale": float(max_scale),
        "disclaimer": ESTIMATED_DISCLAIMER,
    }
