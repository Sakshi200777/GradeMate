"""
Grading Scheme Service.
Provides canonical grading scales, letter-to-point mappings, marks-to-grade conversions,
and official university percentage formulas.
Includes verified Gurugram University CBCS/NEP 10-point scheme.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

TWO_PLACES = Decimal("0.01")

# ==============================================================================
# 1. Gurugram University (Verified Official CBCS/NEP Ordinance)
# Source: Gurugram University Examination Ordinance (gurugramuniversity.ac.in)
# Formula: SGPA = Σ(Ci × Gi) / ΣCi; CGPA = Σ(C_sem × SGPA_sem) / ΣC_sem
# Official Percentage Conversion: Equivalent % = CGPA × 10.0
# Passing Threshold: >= 40.00% (Grade P, 4.0 GP). Below 40.00% = Fail (Grade F, 0.0 GP).
# Letter Grades: O, A+, A, B+, B, C, P, F, Ab. (Note: O and O+ are NOT the same; scheme uses O).
# ==============================================================================
GURUGRAM_10_SCALE = {
    "id": "gurugram_10",
    "name": "Gurugram University 10-Point Scale (CBCS / NEP Official)",
    "institution": "Gurugram University, Haryana",
    "is_official_verified": True,
    "conversion_verified": True,
    "conversion_formula_text": "CGPA × 10.0",
    "conversion_authority": "Gurugram University Examination Ordinance (CBCS/NEP)",
    "max_points": Decimal("10.00"),
    "passing_min_pct": Decimal("40.00"),
    "percentage_multiplier": Decimal("10.00"),
    "formula_description": "SGPA = Σ(Credit × Grade Point) / Σ(Credits) | Verified Ordinance: % = CGPA × 10.0",
    "grades": [
        {
            "letter": "O",
            "points": Decimal("10.00"),
            "min_pct": Decimal("90.00"),
            "max_pct": Decimal("100.00"),
            "desc": "Outstanding (90% - 100%)",
            "is_pass": True,
        },
        {
            "letter": "A+",
            "points": Decimal("9.00"),
            "min_pct": Decimal("80.00"),
            "max_pct": Decimal("89.99"),
            "desc": "Excellent (80% - 89.99%)",
            "is_pass": True,
        },
        {
            "letter": "A",
            "points": Decimal("8.00"),
            "min_pct": Decimal("70.00"),
            "max_pct": Decimal("79.99"),
            "desc": "Very Good (70% - 79.99%)",
            "is_pass": True,
        },
        {
            "letter": "B+",
            "points": Decimal("7.00"),
            "min_pct": Decimal("60.00"),
            "max_pct": Decimal("69.99"),
            "desc": "Good (60% - 69.99%)",
            "is_pass": True,
        },
        {
            "letter": "B",
            "points": Decimal("6.00"),
            "min_pct": Decimal("50.00"),
            "max_pct": Decimal("59.99"),
            "desc": "Above Average (50% - 59.99%)",
            "is_pass": True,
        },
        {
            "letter": "C",
            "points": Decimal("5.00"),
            "min_pct": Decimal("45.00"),
            "max_pct": Decimal("49.99"),
            "desc": "Average (45% - 49.99%)",
            "is_pass": True,
        },
        {
            "letter": "P",
            "points": Decimal("4.00"),
            "min_pct": Decimal("40.00"),
            "max_pct": Decimal("44.99"),
            "desc": "Pass (40% - 44.99%)",
            "is_pass": True,
        },
        {
            "letter": "F",
            "points": Decimal("0.00"),
            "min_pct": Decimal("0.00"),
            "max_pct": Decimal("39.99"),
            "desc": "Fail (<40% - Reappear / Backlog)",
            "is_pass": False,
        },
        {
            "letter": "Ab",
            "points": Decimal("0.00"),
            "min_pct": Decimal("0.00"),
            "max_pct": Decimal("0.00"),
            "desc": "Absent",
            "is_pass": False,
        },
    ],
}

# ==============================================================================
# 2. UGC Standard 10-Point CBCS Scale (National Standard)
# ==============================================================================
UGC_10_SCALE = {
    "id": "ugc_10",
    "name": "Indian UGC 10-Point Scale (CBCS Standard)",
    "institution": "University Grants Commission (UGC)",
    "is_official_verified": True,
    "conversion_verified": True,
    "conversion_formula_text": "CGPA × 10.0",
    "conversion_authority": "UGC Guidelines for Choice-Based Credit System",
    "max_points": Decimal("10.00"),
    "passing_min_pct": Decimal("40.00"),
    "percentage_multiplier": Decimal("10.00"),
    "formula_description": "SGPA = Σ(Credit × Grade Point) / Σ(Credits) | UGC Guidelines: % = CGPA × 10.0",
    "grades": [
        {
            "letter": "O",
            "points": Decimal("10.00"),
            "min_pct": Decimal("90.00"),
            "max_pct": Decimal("100.00"),
            "desc": "Outstanding (90% - 100%)",
            "is_pass": True,
        },
        {
            "letter": "A+",
            "points": Decimal("9.00"),
            "min_pct": Decimal("80.00"),
            "max_pct": Decimal("89.99"),
            "desc": "Excellent (80% - 89.99%)",
            "is_pass": True,
        },
        {
            "letter": "A",
            "points": Decimal("8.00"),
            "min_pct": Decimal("70.00"),
            "max_pct": Decimal("79.99"),
            "desc": "Very Good (70% - 79.99%)",
            "is_pass": True,
        },
        {
            "letter": "B+",
            "points": Decimal("7.00"),
            "min_pct": Decimal("60.00"),
            "max_pct": Decimal("69.99"),
            "desc": "Good (60% - 69.99%)",
            "is_pass": True,
        },
        {
            "letter": "B",
            "points": Decimal("6.00"),
            "min_pct": Decimal("50.00"),
            "max_pct": Decimal("59.99"),
            "desc": "Above Average (50% - 59.99%)",
            "is_pass": True,
        },
        {
            "letter": "C",
            "points": Decimal("5.00"),
            "min_pct": Decimal("45.00"),
            "max_pct": Decimal("49.99"),
            "desc": "Average (45% - 49.99%)",
            "is_pass": True,
        },
        {
            "letter": "P",
            "points": Decimal("4.00"),
            "min_pct": Decimal("40.00"),
            "max_pct": Decimal("44.99"),
            "desc": "Pass (40% - 44.99%)",
            "is_pass": True,
        },
        {
            "letter": "F",
            "points": Decimal("0.00"),
            "min_pct": Decimal("0.00"),
            "max_pct": Decimal("39.99"),
            "desc": "Fail (<40% - Reappear / Backlog)",
            "is_pass": False,
        },
        {
            "letter": "Ab",
            "points": Decimal("0.00"),
            "min_pct": Decimal("0.00"),
            "max_pct": Decimal("0.00"),
            "desc": "Absent",
            "is_pass": False,
        },
    ],
}

# ==============================================================================
# 3. US Collegiate 4.0 Scale
# Note: US collegiate GPA has no single nationally verified percentage conversion ordinance.
# Marked as conversion_verified=False so system transparently displays "Conversion formula not verified".
# ==============================================================================
US_4_SCALE = {
    "id": "us_4",
    "name": "US Standard 4.0 Scale",
    "institution": "US Collegiate Standards",
    "is_official_verified": False,
    "conversion_verified": False,
    "conversion_formula_text": None,
    "conversion_authority": None,
    "max_points": Decimal("4.00"),
    "passing_min_pct": Decimal("60.00"),
    "percentage_multiplier": None,
    "formula_description": "GPA = Σ(Credits × Quality Points) / Σ(Credits) | Conversion formula not verified",
    "grades": [
        {"letter": "A+", "points": Decimal("4.00"), "min_pct": Decimal("97.00"), "max_pct": Decimal("100.00"), "desc": "A+ (97% - 100%)", "is_pass": True},
        {"letter": "A", "points": Decimal("4.00"), "min_pct": Decimal("93.00"), "max_pct": Decimal("96.99"), "desc": "A (93% - 96.9%)", "is_pass": True},
        {"letter": "A-", "points": Decimal("3.70"), "min_pct": Decimal("90.00"), "max_pct": Decimal("92.99"), "desc": "A- (90% - 92.9%)", "is_pass": True},
        {"letter": "B+", "points": Decimal("3.30"), "min_pct": Decimal("87.00"), "max_pct": Decimal("89.99"), "desc": "B+ (87% - 89.9%)", "is_pass": True},
        {"letter": "B", "points": Decimal("3.00"), "min_pct": Decimal("83.00"), "max_pct": Decimal("86.99"), "desc": "B (83% - 86.9%)", "is_pass": True},
        {"letter": "B-", "points": Decimal("2.70"), "min_pct": Decimal("80.00"), "max_pct": Decimal("82.99"), "desc": "B- (80% - 82.9%)", "is_pass": True},
        {"letter": "C+", "points": Decimal("2.30"), "min_pct": Decimal("77.00"), "max_pct": Decimal("79.99"), "desc": "C+ (77% - 79.9%)", "is_pass": True},
        {"letter": "C", "points": Decimal("2.00"), "min_pct": Decimal("73.00"), "max_pct": Decimal("76.99"), "desc": "C (73% - 76.9%)", "is_pass": True},
        {"letter": "C-", "points": Decimal("1.70"), "min_pct": Decimal("70.00"), "max_pct": Decimal("72.99"), "desc": "C- (70% - 72.9%)", "is_pass": True},
        {"letter": "D+", "points": Decimal("1.30"), "min_pct": Decimal("67.00"), "max_pct": Decimal("69.99"), "desc": "D+ (67% - 69.9%)", "is_pass": True},
        {"letter": "D", "points": Decimal("1.00"), "min_pct": Decimal("60.00"), "max_pct": Decimal("66.99"), "desc": "D (60% - 66.9%)", "is_pass": True},
        {"letter": "F", "points": Decimal("0.00"), "min_pct": Decimal("0.00"), "max_pct": Decimal("59.99"), "desc": "F (<60%)", "is_pass": False},
        {"letter": "Ab", "points": Decimal("0.00"), "min_pct": Decimal("0.00"), "max_pct": Decimal("0.00"), "desc": "Absent", "is_pass": False},
    ],
}

AVAILABLE_SCALES = {
    "gurugram_10": GURUGRAM_10_SCALE,
    "ugc_10": UGC_10_SCALE,
    "us_4": US_4_SCALE,
}


def to_decimal(val: Any) -> Decimal:
    """Converts value safely to Decimal."""
    if val is None or val == "":
        return Decimal("0.00")
    if isinstance(val, Decimal):
        return val
    try:
        return Decimal(str(val))
    except Exception:
        return Decimal("0.00")


def get_grading_scale(scale_name: str = "gurugram_10") -> dict:
    """Retrieve grading scale dictionary by identifier, defaulting to Gurugram 10-point."""
    if scale_name not in AVAILABLE_SCALES:
        # Fallback to gurugram_10 or ugc_10
        return AVAILABLE_SCALES.get("gurugram_10", UGC_10_SCALE)
    return AVAILABLE_SCALES[scale_name]


def get_scale_max(scale_name: str = "gurugram_10") -> Decimal:
    """Retrieve the maximum achievable grade point for a given scale."""
    scale = get_grading_scale(scale_name)
    return scale["max_points"]


def get_grade_point(scale_name: str, letter: str) -> Decimal:
    """
    Map a letter grade to its exact Decimal grade point.
    Adheres strictly to the configured scale: does not assume O and O+ are the same.
    """
    scale = get_grading_scale(scale_name)
    target = letter.strip().upper()

    for item in scale["grades"]:
        if item["letter"].upper() == target:
            return item["points"]
    return Decimal("0.00")


def get_grade_options(scale_name: str = "gurugram_10") -> list[dict]:
    """Return JSON/template friendly list of available grades for selection."""
    scale = get_grading_scale(scale_name)
    return [
        {
            "letter": g["letter"],
            "points": float(g["points"]),
            "desc": g["desc"],
            "min_pct": float(g.get("min_pct", 0)),
            "max_pct": float(g.get("max_pct", 100)),
            "is_pass": g.get("is_pass", True),
        }
        for g in scale["grades"]
    ]


def calculate_grade_from_percentage(
    percentage: Decimal | float | int, scale_name: str = "gurugram_10"
) -> dict:
    """
    Determines exact grade letter, grade point, and pass/fail status
    from a percentage value (0.00 - 100.00%) using official scale thresholds.
    """
    pct = to_decimal(percentage).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    scale = get_grading_scale(scale_name)

    # Clamp bounds: cannot exceed 100.0 or be below 0
    if pct > Decimal("100.00"):
        pct = Decimal("100.00")
    elif pct < Decimal("0.00"):
        pct = Decimal("0.00")

    for g in scale["grades"]:
        if g["letter"] == "Ab":
            continue
        min_p = g.get("min_pct", Decimal("0.00"))
        # Top grade 'O' or 'A+' matches up to 100.00 inclusive
        if pct >= min_p:
            return {
                "percentage": pct,
                "grade_letter": g["letter"],
                "grade_point": g["points"],
                "grade_desc": g["desc"],
                "is_pass": g.get("is_pass", True),
                "status": "Passed" if g.get("is_pass", True) else "Failed",
            }

    # Default fallback to Fail
    fail_grade = next((g for g in scale["grades"] if g["letter"] == "F"), None)
    return {
        "percentage": pct,
        "grade_letter": "F",
        "grade_point": Decimal("0.00"),
        "grade_desc": fail_grade["desc"] if fail_grade else "Fail (<40%)",
        "is_pass": False,
        "status": "Failed",
    }


def calculate_grade_from_marks(
    marks_obtained: Any,
    max_marks: Any = 100.0,
    scale_name: str = "gurugram_10",
) -> dict:
    """
    Calculates percentage and official letter grade from obtained and maximum marks.
    Validates input bounds.
    """
    obtained = to_decimal(marks_obtained)
    maximum = to_decimal(max_marks)

    if maximum <= Decimal("0.00"):
        maximum = Decimal("100.00")

    if obtained < Decimal("0.00"):
        obtained = Decimal("0.00")
    elif obtained > maximum:
        # Cannot exceed maximum marks
        obtained = maximum

    pct = (obtained / maximum * Decimal("100.00")).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    grade_info = calculate_grade_from_percentage(pct, scale_name=scale_name)
    grade_info["marks_obtained"] = obtained
    grade_info["max_marks"] = maximum
    return grade_info


def get_conversion_metadata(scale_name: str = "gurugram_10") -> dict:
    """
    Returns official university percentage conversion metadata for the active grading scheme.
    Indicates whether a verified ordinance formula is active.
    """
    scale = get_grading_scale(scale_name)
    verified = bool(scale.get("conversion_verified", False))
    return {
        "is_verified": verified,
        "formula_text": scale.get("conversion_formula_text"),
        "authority": scale.get("conversion_authority"),
        "display_status": (
            scale.get("conversion_formula_text") if verified else "Conversion formula not verified"
        ),
    }


def convert_cgpa_to_percentage(cgpa: Any, scale_name: str = "gurugram_10") -> Decimal | None:
    """
    Applies the official university conversion formula to convert CGPA to percentage.
    Only calculates a conversion when its formula is verified from an applicable official ordinance.
    For Gurugram University: Official % = CGPA * 10.0 (Gurugram University Examination Ordinance).
    If the official formula is unavailable or unverified, returns None.
    """
    scale = get_grading_scale(scale_name)
    if not scale.get("conversion_verified", False):
        return None

    multiplier = scale.get("percentage_multiplier")
    if multiplier is None:
        return None

    dec_cgpa = to_decimal(cgpa)
    converted = (dec_cgpa * to_decimal(multiplier)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return min(Decimal("100.00"), max(Decimal("0.00"), converted))


