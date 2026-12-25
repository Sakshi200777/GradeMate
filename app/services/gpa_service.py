"""
GPA & Marks Calculation Service (Credit-Free Percentage-Based Method).
Calculates Estimated SGPA, Estimated CGPA, Actual Marks Percentage,
and subject-level university grades/grade points using exact Decimal arithmetic.

Core Formulas:
- Actual Marks Percentage = (Total Obtained Marks / Total Maximum Marks) * 100
- Semester Estimated SGPA = (Semester Obtained Marks / Semester Maximum Marks) * 10
- Cumulative Estimated CGPA = (Total Obtained Marks Across Semesters / Total Maximum Marks Across Semesters) * 10
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.services.grading_service import (
    calculate_grade_from_marks,
    calculate_grade_from_percentage,
    get_grade_point,
    get_grading_scale,
)

TWO_PLACES = Decimal("0.01")
ESTIMATED_DISCLAIMER = (
    "Estimated academic performance calculated using percentage-based equal weightage. "
    "Official university SGPA/CGPA may follow different rules."
)


def to_decimal(val: Any) -> Decimal:
    """Safely converts string, int, float, or Decimal to Decimal."""
    if val is None or val == "":
        return Decimal("0.00")
    if isinstance(val, Decimal):
        return val
    try:
        return Decimal(str(val))
    except Exception:
        return Decimal("0.00")


def _scale_max_decimal(scale_name: str = "gurugram_10") -> Decimal:
    scale_obj = get_grading_scale(scale_name)
    max_pts = to_decimal(scale_obj.get("max_points", Decimal("10.00")))
    return max_pts if max_pts > Decimal("0.00") else Decimal("10.00")


def calculate_sgpa(
    subjects_data: list[dict | Any],
    scale_name: str = "gurugram_10",
    calculation_mode: str = "percentage_based",
) -> dict:
    """
    Computes Estimated SGPA and Actual Marks Percentage for a semester using the
    credit-free percentage-based method:
        Estimated SGPA = (Semester Obtained Marks / Semester Maximum Marks) * 10

    Subject grades and grade points are automatically determined from marks using
    the selected official grading scheme as subject-level academic information,
    without assigning or using subject credits, credit points, or quality points.
    """
    scale_max = _scale_max_decimal(scale_name)
    total_marks_obtained = Decimal("0.00")
    total_max_marks = Decimal("0.00")
    total_subject_grade_points = Decimal("0.00")
    non_audit_count = 0
    has_marks_entered = False
    passed_count = 0
    failed_count = 0
    processed_subjects = []

    for item in subjects_data:
        if isinstance(item, dict):
            name = (item.get("course_name") or "").strip() or "Untitled Subject"
            code = (item.get("course_code") or "").strip()
            is_audit = bool(item.get("is_audit", False))
            raw_marks_obt = item.get("marks_obtained")
            raw_max_m = item.get("max_marks")
            raw_grade_letter = item.get("grade_letter")
            raw_grade_point = item.get("grade_point")
            subject_type = item.get("subject_type", "Theory")
        else:
            name = getattr(item, "course_name", "Untitled Subject")
            code = getattr(item, "course_code", "")
            is_audit = bool(getattr(item, "is_audit", False))
            raw_marks_obt = getattr(item, "marks_obtained", None)
            raw_max_m = getattr(item, "max_marks", None)
            raw_grade_letter = getattr(item, "grade_letter", None)
            raw_grade_point = getattr(item, "grade_point", None)
            subject_type = getattr(item, "subject_type", "Theory")

        marks_obtained = None
        max_marks = Decimal("100.00")
        marks_pct = None

        if raw_marks_obt is not None and str(raw_marks_obt).strip() != "":
            has_marks_entered = True
            marks_obtained = to_decimal(raw_marks_obt)
            max_marks = (
                to_decimal(raw_max_m)
                if raw_max_m not in (None, "")
                else Decimal("100.00")
            )
            if max_marks <= Decimal("0.00"):
                max_marks = Decimal("100.00")

            marks_obtained = max(Decimal("0.00"), min(marks_obtained, max_marks))

            grade_result = calculate_grade_from_marks(marks_obtained, max_marks, scale_name=scale_name)
            grade_letter = grade_result["grade_letter"]
            grade_point = grade_result["grade_point"]
            marks_pct = grade_result["percentage"]
            is_pass = grade_result["is_pass"]
        else:
            grade_letter = str(raw_grade_letter or "P").strip().upper()
            if raw_grade_point is not None and str(raw_grade_point).strip() != "":
                grade_point = to_decimal(raw_grade_point)
            else:
                grade_point = get_grade_point(scale_name, grade_letter)
            is_pass = grade_point > Decimal("0.00") and grade_letter not in ("F", "AB")

        if not is_audit:
            non_audit_count += 1
            total_subject_grade_points += grade_point
            if marks_obtained is not None:
                total_marks_obtained += marks_obtained
                total_max_marks += max_marks

            if is_pass:
                passed_count += 1
            else:
                failed_count += 1

        processed_subjects.append({
            "course_code": code,
            "course_name": name,
            "credits": Decimal("0.00"),
            "marks_obtained": marks_obtained,
            "max_marks": max_marks,
            "marks_percentage": marks_pct,
            "grade_letter": grade_letter,
            "grade_point": grade_point,
            "earned_points": Decimal("0.00"),
            "credit_points": Decimal("0.00"),
            "subject_type": subject_type,
            "is_audit": is_audit,
            "is_pass": is_pass,
            "status": "Passed" if is_pass else "Failed / Reappear",
        })

    # Core Marks-Based Calculation (no credits or grade points):
    # Actual Marks Percentage = (Obtained / Maximum) * 100
    # Marks-Based SGPA = (Obtained / Maximum) * scale_max
    if total_max_marks > Decimal("0.00"):
        marks_percentage = (
            (total_marks_obtained / total_max_marks) * Decimal("100.00")
        ).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        sgpa = (
            (total_marks_obtained / total_max_marks) * scale_max
        ).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    else:
        marks_percentage = Decimal("0.00")
        sgpa = Decimal("0.00")

    if has_marks_entered and total_max_marks > Decimal("0.00"):
        overall_grade = calculate_grade_from_percentage(marks_percentage, scale_name=scale_name)["grade_letter"]
    else:
        overall_grade = "—"

    if failed_count == 0 and non_audit_count > 0:
        overall_status = "Passed (Marks-Based)"
    elif failed_count > 0:
        overall_status = f"Reappear / Backlog in {failed_count} Subject{'s' if failed_count > 1 else ''}"
    else:
        overall_status = "No Subjects Recorded"

    return {
        "sgpa": sgpa,
        "total_credits": Decimal("0.00"),
        "total_grade_points": Decimal("0.00"),
        "total_subject_grade_points": Decimal("0.00"),
        "non_audit_count": non_audit_count,
        "calculation_mode": "marks_based",
        "effective_mode": "marks_based",
        "is_estimated": False,
        "sgpa_label": "Marks-Based SGPA",
        "has_missing_credits": False,
        "missing_credit_subjects": [],
        "total_marks_obtained": total_marks_obtained.quantize(TWO_PLACES, rounding=ROUND_HALF_UP),
        "total_max_marks": total_max_marks.quantize(TWO_PLACES, rounding=ROUND_HALF_UP),
        "marks_percentage": marks_percentage,
        "official_converted_percentage": None,
        "converted_percentage": None,
        "conversion_verified": False,
        "conversion_display": None,
        "conversion_formula_label": ESTIMATED_DISCLAIMER,
        "disclaimer": ESTIMATED_DISCLAIMER,
        "has_marks": has_marks_entered,
        "passed_count": passed_count,
        "failed_count": failed_count,
        "overall_grade": overall_grade,
        "overall_status": overall_status,
        "subjects": processed_subjects,
    }


def extract_semester_marks(sem: Any, scale_name: str = "gurugram_10") -> tuple[Decimal, Decimal, Decimal, Decimal]:
    """
    Extracts exact (marks_obtained, max_marks, marks_percentage, estimated_sgpa)
    from subject-level marks when present, falling back cleanly to semester-level
    marks fields or grade-only average if no marks were entered.
    Never uses credits or credit points.
    """
    scale_max = _scale_max_decimal(scale_name)
    subs = getattr(sem, "subjects", None) or []
    non_audit_subs = [s for s in subs if not getattr(s, "is_audit", False)]

    sub_marks = Decimal("0.00")
    sub_max = Decimal("0.00")
    has_sub_marks = False

    for s in non_audit_subs:
        raw_m = getattr(s, "marks_obtained", None)
        if raw_m is not None and str(raw_m).strip() != "":
            has_sub_marks = True
            raw_mx = getattr(s, "max_marks", None)
            mx_val = to_decimal(raw_mx) if raw_mx not in (None, "") and to_decimal(raw_mx) > Decimal("0.00") else Decimal("100.00")
            m_val = max(Decimal("0.00"), min(to_decimal(raw_m), mx_val))
            sub_marks += m_val
            sub_max += mx_val

    if has_sub_marks and sub_max > Decimal("0.00"):
        marks_obt = sub_marks.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        max_m = sub_max.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        pct = ((marks_obt / max_m) * Decimal("100.00")).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        sgpa = ((marks_obt / max_m) * scale_max).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        return marks_obt, max_m, pct, sgpa

    sem_obt = max(Decimal("0.00"), to_decimal(getattr(sem, "total_marks_obtained", 0)))
    sem_max = max(Decimal("0.00"), to_decimal(getattr(sem, "total_max_marks", 0)))
    if sem_max > Decimal("0.00"):
        marks_obt = sem_obt.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        max_m = sem_max.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        pct = ((marks_obt / max_m) * Decimal("100.00")).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        sgpa = ((marks_obt / max_m) * scale_max).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        return marks_obt, max_m, pct, sgpa

    return Decimal("0.00"), Decimal("0.00"), Decimal("0.00"), Decimal("0.00")


def extract_semester_totals(sem: Any, scale_name: str = "gurugram_10") -> tuple[Decimal, Decimal, Decimal]:
    """Compatibility helper returning (marks_obtained, max_marks, estimated_sgpa)."""
    marks_obt, max_m, _, sgpa = extract_semester_marks(sem, scale_name=scale_name)
    return marks_obt, max_m, sgpa


def calculate_cgpa(semesters: list[Any], scale_name: str = "gurugram_10") -> dict:
    """
    Computes Cumulative Estimated CGPA across saved semesters using ONLY
    total marks obtained and total maximum marks:

        Estimated CGPA = (Total Obtained Marks Across All Semesters / Total Maximum Marks Across All Semesters) * 10
        Actual Marks Percentage = (Total Obtained Marks / Total Maximum Marks) * 100

    Enforces One Semester Rule: if only 1 semester is saved, Estimated CGPA == Estimated SGPA.
    """
    scale_max = _scale_max_decimal(scale_name)
    cumulative_marks_obtained = Decimal("0.00")
    cumulative_max_marks = Decimal("0.00")
    cumulative_passed = 0
    cumulative_failed = 0
    has_any_marks = False
    trend = []
    latest_sgpa = None

    sorted_semesters = sorted(semesters or [], key=lambda s: getattr(s, "semester_number", 0))

    # Deduplicate by semester_number so duplicate rows never double-count
    deduped_semesters = []
    seen_sem_numbers: set[int] = set()
    for sem in sorted_semesters:
        try:
            s_num = int(getattr(sem, "semester_number", 0) or 0)
        except Exception:
            s_num = 0
        if s_num >= 1:
            if s_num in seen_sem_numbers:
                continue
            seen_sem_numbers.add(s_num)
        deduped_semesters.append(sem)
    sorted_semesters = deduped_semesters

    for sem in sorted_semesters:
        sem_marks_obt, sem_max_m, sem_marks_pct, sem_sgpa = extract_semester_marks(sem, scale_name=scale_name)
        subs = getattr(sem, "subjects", None) or []
        non_audit_subs = [s for s in subs if not getattr(s, "is_audit", False)]

        if sem_max_m > Decimal("0.00"):
            has_any_marks = True
            cumulative_marks_obtained += sem_marks_obt
            cumulative_max_marks += sem_max_m

        if non_audit_subs:
            sem_passed = sum(
                1 for s in non_audit_subs
                if getattr(s, "is_pass", str(getattr(s, "grade_letter", "P")).upper() not in ("F", "AB"))
            )
            sem_failed = len(non_audit_subs) - sem_passed
        else:
            sem_passed = int(getattr(sem, "passed_count", 0) or 0)
            sem_failed = int(getattr(sem, "failed_count", 0) or 0)

        cumulative_passed += sem_passed
        cumulative_failed += sem_failed

        if cumulative_max_marks > Decimal("0.00"):
            running_cgpa = (
                (cumulative_marks_obtained / cumulative_max_marks) * scale_max
            ).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        else:
            running_cgpa = Decimal("0.00")

        trend.append({
            "semester_number": getattr(sem, "semester_number", 1),
            "academic_term": getattr(sem, "academic_term", f"Semester {getattr(sem, 'semester_number', 1)}"),
            "sgpa": float(sem_sgpa),
            "cgpa": float(running_cgpa),
            "marks_obtained": float(sem_marks_obt),
            "max_marks": float(sem_max_m),
            "marks_percentage": float(sem_marks_pct),
            "calculation_method": "marks_based",
            "is_estimated": False,
        })

        latest_sgpa = sem_sgpa

    if cumulative_max_marks > Decimal("0.00"):
        cumulative_marks_percentage = (
            (cumulative_marks_obtained / cumulative_max_marks) * Decimal("100.00")
        ).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        cgpa = (
            (cumulative_marks_obtained / cumulative_max_marks) * scale_max
        ).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    else:
        cumulative_marks_percentage = Decimal("0.00")
        cgpa = Decimal("0.00")

    return {
        "cgpa": cgpa,
        "total_credits": Decimal("0.00"),
        "total_grade_points": Decimal("0.00"),
        "calculation_method": "marks_based",
        "calculation_method_label": "Marks-Based CGPA",
        "is_estimated": False,
        "cumulative_marks_obtained": cumulative_marks_obtained.quantize(TWO_PLACES, rounding=ROUND_HALF_UP),
        "cumulative_max_marks": cumulative_max_marks.quantize(TWO_PLACES, rounding=ROUND_HALF_UP),
        "cumulative_marks_percentage": cumulative_marks_percentage,
        "official_cgpa_percentage": None,
        "converted_percentage": None,
        "official_converted_percentage": None,
        "conversion_verified": False,
        "conversion_display": None,
        "conversion_formula_label": ESTIMATED_DISCLAIMER,
        "disclaimer": ESTIMATED_DISCLAIMER,
        "cumulative_passed_count": cumulative_passed,
        "cumulative_failed_count": cumulative_failed,
        "has_marks": has_any_marks,
        "semesters_count": len(sorted_semesters),
        "latest_sgpa": latest_sgpa,
        "trend": trend,
    }


def calculate_yearwise_cgpa_summary(
    semesters: list[Any], scale_name: str = "gurugram_10"
) -> dict:
    """
    Computes percentage-based Year-Wise Estimated CGPA for all four academic years:
    - First Year: Semester 1 + Semester 2
    - Second Year: Semester 3 + Semester 4
    - Third Year: Semester 5 + Semester 6
    - Fourth Year: Semester 7 + Semester 8

    Uses Year Marks = sum(Obtained Marks) / sum(Maximum Marks) * 10.
    """
    scale_max_dec = _scale_max_decimal(scale_name)
    scale_max = float(scale_max_dec)

    sem_map: dict[int, Any] = {}
    for sem in semesters or []:
        try:
            s_num = int(getattr(sem, "semester_number", 0) or 0)
        except Exception:
            s_num = 0
        if s_num >= 1 and s_num not in sem_map:
            sem_map[s_num] = sem

    year_definitions = [
        (1, "First Year", 1, 2),
        (2, "Second Year", 3, 4),
        (3, "Third Year", 5, 6),
        (4, "Fourth Year", 7, 8),
    ]

    years_list = []
    years_by_num = {}

    for year_num, year_name, s1_num, s2_num in year_definitions:
        sem1_obj = sem_map.get(s1_num)
        sem2_obj = sem_map.get(s2_num)

        def _slot_payload(obj: Any, num: int) -> tuple[dict, Decimal, Decimal, bool]:
            if not obj:
                return (
                    {
                        "semester_number": num,
                        "is_recorded": False,
                        "semester_id": None,
                        "academic_term": f"Semester {num}",
                        "sgpa": None,
                        "marks_obtained": 0.0,
                        "max_marks": 0.0,
                        "marks_percentage": None,
                    },
                    Decimal("0.00"),
                    Decimal("0.00"),
                    False,
                )
            obt, mx, pct, sgpa = extract_semester_marks(obj, scale_name=scale_name)
            return (
                {
                    "semester_number": num,
                    "is_recorded": True,
                    "semester_id": getattr(obj, "id", None),
                    "academic_term": getattr(obj, "academic_term", None) or f"Semester {num}",
                    "sgpa": float(sgpa),
                    "marks_obtained": float(obt),
                    "max_marks": float(mx),
                    "marks_percentage": float(pct),
                },
                obt,
                mx,
                True,
            )

        s1_info, m1, mx1, rec1 = _slot_payload(sem1_obj, s1_num)
        s2_info, m2, mx2, rec2 = _slot_payload(sem2_obj, s2_num)

        is_complete = rec1 and rec2
        total_obt = m1 + m2
        total_mx = mx1 + mx2
        missing_semesters = []
        if not rec1:
            missing_semesters.append(s1_num)
        if not rec2:
            missing_semesters.append(s2_num)

        if is_complete:
            if total_mx > Decimal("0.00"):
                year_pct_dec = ((total_obt / total_mx) * Decimal("100.00")).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
                year_cgpa_dec = ((total_obt / total_mx) * scale_max_dec).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
            else:
                year_pct_dec = Decimal("0.00")
                year_cgpa_dec = Decimal("0.00")
            year_cgpa = float(year_cgpa_dec)
            year_percentage = float(year_pct_dec)
            status = "Completed"
            message = None
        else:
            year_cgpa = None
            year_percentage = None
            status = "Pending"
            message = "Semester data is incomplete. Please add both semesters to calculate Year-Wise Estimated CGPA."

        year_record = {
            "year_number": year_num,
            "year_name": year_name,
            "short_label": f"Year {year_num}",
            "semester_pair_label": f"Semester {s1_num} + Semester {s2_num}",
            "sem1": s1_info,
            "sem2": s2_info,
            "is_complete": is_complete,
            "status": status,
            "missing_semesters": missing_semesters,
            "total_marks_obtained": float(total_obt),
            "total_max_marks": float(total_mx),
            "year_cgpa": year_cgpa,
            "year_percentage": year_percentage,
            "conversion_verified": False,
            "conversion_formula_label": ESTIMATED_DISCLAIMER,
            "scale_max": scale_max,
            "message": message,
        }
        years_list.append(year_record)
        years_by_num[str(year_num)] = year_record

    completed_years = [y for y in years_list if y["is_complete"] and y["year_cgpa"] is not None]
    default_selected_year = (
        completed_years[-1]["year_number"]
        if completed_years
        else next(
            (y["year_number"] for y in years_list if y["sem1"]["is_recorded"] or y["sem2"]["is_recorded"]),
            1,
        )
    )

    semester_slots = []
    max_sem_slot = max([8] + list(sem_map.keys()))
    for s_num in range(1, max_sem_slot + 1):
        obj = sem_map.get(s_num)
        if obj:
            obt, mx, pct, sgpa = extract_semester_marks(obj, scale_name=scale_name)
            semester_slots.append({
                "semester_number": s_num,
                "is_recorded": True,
                "semester_id": getattr(obj, "id", None),
                "academic_term": getattr(obj, "academic_term", None) or f"Semester {s_num}",
                "sgpa": float(sgpa),
                "marks_obtained": float(obt),
                "max_marks": float(mx),
                "marks_percentage": float(pct),
            })
        else:
            semester_slots.append({
                "semester_number": s_num,
                "is_recorded": False,
                "semester_id": None,
                "academic_term": f"Semester {s_num}",
                "sgpa": None,
                "marks_obtained": 0.0,
                "max_marks": 0.0,
                "marks_percentage": None,
            })

    return {
        "years": years_list,
        "years_by_num": years_by_num,
        "semester_slots": semester_slots,
        "default_selected_year": default_selected_year,
        "completed_count": len(completed_years),
        "scale_name": scale_name,
        "scale_max": scale_max,
        "conversion_verified": False,
        "chart": {
            "labels": [y["year_name"] for y in years_list],
            "values": [y["year_cgpa"] for y in years_list],
            "percentages": [y["year_percentage"] for y in years_list],
            "statuses": [y["status"] for y in years_list],
            "scale_max": scale_max,
        },
    }


def calculate_custom_yearwise_cgpa(
    semesters: list[Any],
    selected_sem_numbers: list[int],
    custom_label: str | None = None,
    scale_name: str = "gurugram_10",
) -> dict:
    """
    Calculates percentage-based Year-Wise Estimated CGPA for any user-selected
    combination of semesters:
        Estimated CGPA = (Sum Obtained Marks / Sum Max Marks) * 10
    """
    scale_max_dec = _scale_max_decimal(scale_name)
    scale_max = float(scale_max_dec)

    sem_map: dict[int, Any] = {}
    for sem in semesters or []:
        try:
            s_num = int(getattr(sem, "semester_number", 0) or 0)
        except Exception:
            s_num = 0
        if s_num >= 1 and s_num not in sem_map:
            sem_map[s_num] = sem

    clean_selected: list[int] = []
    for raw_num in selected_sem_numbers or []:
        try:
            n = int(raw_num)
        except Exception:
            continue
        if n >= 1 and n not in clean_selected:
            clean_selected.append(n)
    clean_selected.sort()

    pair_to_year = {
        (1, 2): "First Year",
        (3, 4): "Second Year",
        (5, 6): "Third Year",
        (7, 8): "Fourth Year",
    }
    if custom_label and custom_label.strip():
        academic_year_label = custom_label.strip()
    elif tuple(clean_selected) in pair_to_year:
        academic_year_label = pair_to_year[tuple(clean_selected)]
    elif clean_selected:
        academic_year_label = "Custom Semester Selection"
    else:
        academic_year_label = "No Semesters Selected"

    selected_details = []
    missing_semesters = []
    total_obt = Decimal("0.00")
    total_max = Decimal("0.00")

    for s_num in clean_selected:
        obj = sem_map.get(s_num)
        if obj:
            obt, mx, pct, sgpa = extract_semester_marks(obj, scale_name=scale_name)
            total_obt += obt
            total_max += mx
            selected_details.append({
                "semester_number": s_num,
                "is_recorded": True,
                "semester_id": getattr(obj, "id", None),
                "academic_term": getattr(obj, "academic_term", None) or f"Semester {s_num}",
                "sgpa": float(sgpa),
                "marks_obtained": float(obt),
                "max_marks": float(mx),
                "marks_percentage": float(pct),
                "status": "Recorded",
            })
        else:
            missing_semesters.append(s_num)
            selected_details.append({
                "semester_number": s_num,
                "is_recorded": False,
                "semester_id": None,
                "academic_term": f"Semester {s_num}",
                "sgpa": None,
                "marks_obtained": None,
                "max_marks": None,
                "marks_percentage": None,
                "status": "Semester Data Missing",
            })

    has_selection = len(clean_selected) > 0
    is_complete = has_selection and len(missing_semesters) == 0

    if is_complete:
        if total_max > Decimal("0.00"):
            year_pct_dec = ((total_obt / total_max) * Decimal("100.00")).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
            year_cgpa_dec = ((total_obt / total_max) * scale_max_dec).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        else:
            year_pct_dec = Decimal("0.00")
            year_cgpa_dec = Decimal("0.00")

        year_cgpa = float(year_cgpa_dec)
        year_percentage = float(year_pct_dec)

        if year_cgpa >= scale_max * 0.85:
            grade_equivalent = "Outstanding (Distinction)"
        elif year_cgpa >= scale_max * 0.70:
            grade_equivalent = "First Class (Very Good)"
        elif year_cgpa >= scale_max * 0.60:
            grade_equivalent = "First Class"
        elif year_cgpa >= scale_max * 0.50:
            grade_equivalent = "Second Class"
        elif year_cgpa >= scale_max * 0.40:
            grade_equivalent = "Pass Standing"
        else:
            grade_equivalent = "Below Passing Threshold"

        if total_max > Decimal("0.00"):
            obt_terms = " + ".join(f"{d['marks_obtained']:.0f}" for d in selected_details)
            max_terms = " + ".join(f"{d['max_marks']:.0f}" for d in selected_details)
            formula_breakdown = (
                f"(({obt_terms}) / ({max_terms})) × {scale_max:.0f} = "
                f"({float(total_obt):.0f} / {float(total_max):.0f}) × {scale_max:.0f} = "
                f"{year_cgpa:.2f} / {scale_max:.0f} ({year_percentage:.2f}%)"
            )
        else:
            formula_breakdown = f"Average across {len(selected_details)} semester(s) = {year_cgpa:.2f} / {scale_max:.0f}"
        status = "Completed"
        message = None
    else:
        year_cgpa = None
        year_percentage = None
        grade_equivalent = "Semester Data Missing"
        formula_breakdown = "Requires valid saved records for all selected semesters."
        status = "Semester Data Missing"
        if not has_selection:
            message = "Please select at least one semester to calculate Year-Wise Estimated CGPA."
        else:
            missing_str = ", ".join(f"Semester {n}" for n in missing_semesters)
            message = f"Semester Data Missing ({missing_str}). Please add the missing semester record(s) to calculate Year-Wise Estimated CGPA."

    return {
        "academic_year": academic_year_label,
        "selected_semesters": clean_selected,
        "semester_details": selected_details,
        "missing_semesters": missing_semesters,
        "is_complete": is_complete,
        "status": status,
        "total_marks_obtained": float(total_obt),
        "total_max_marks": float(total_max),
        "year_cgpa": year_cgpa,
        "year_percentage": year_percentage,
        "grade_equivalent": grade_equivalent,
        "conversion_verified": False,
        "conversion_formula_label": ESTIMATED_DISCLAIMER,
        "scale_max": scale_max,
        "formula_breakdown": formula_breakdown,
        "message": message,
    }


def resolve_subject_marks(
    semester: Any,
    course_code: str | None,
    course_name: str | None = None,
) -> tuple[Decimal | None, Decimal | None]:
    """
    Looks up (marks_obtained, max_marks) for a subject within a specific semester
    matching by (semester.id, normalized course_code) first, with fallback to
    normalized course_name only when course_code is blank.
    """
    sem_id = getattr(semester, "id", None)
    subs = getattr(semester, "subjects", None) or []
    target_code = str(course_code or "").strip().upper()
    target_name = str(course_name or "").strip().lower()

    if target_code:
        for sub in subs:
            if sem_id is not None and getattr(sub, "semester_id", sem_id) != sem_id:
                continue
            sub_code = str(getattr(sub, "course_code", "") or "").strip().upper()
            if sub_code == target_code:
                return getattr(sub, "marks_obtained", None), getattr(sub, "max_marks", None)

    if not target_code and target_name:
        for sub in subs:
            if sem_id is not None and getattr(sub, "semester_id", sem_id) != sem_id:
                continue
            sub_name = str(getattr(sub, "course_name", "") or "").strip().lower()
            if sub_name == target_name:
                return getattr(sub, "marks_obtained", None), getattr(sub, "max_marks", None)

    return None, None


def sync_semester_subjects(
    semester: Any,
    calc_subjects: list[dict],
    user_id: int,
) -> list[Any]:
    """
    Synchronizes Subject rows for a Semester record without corrupting unrelated records.
    Matches existing subjects using (semester.id, normalized course_code) primarily,
    falling back to (semester.id, course_name) only when course_code is empty.
    """
    from app.extensions import db
    from app.models.subject import Subject

    existing_subs = (
        Subject.query.filter_by(semester_id=semester.id)
        .order_by(Subject.id.asc())
        .all()
    )

    by_code: dict[tuple[int, str], list[Subject]] = {}
    by_name: dict[tuple[int, str], list[Subject]] = {}
    for sub in existing_subs:
        code_key = str(sub.course_code or "").strip().upper()
        if code_key:
            by_code.setdefault((semester.id, code_key), []).append(sub)
        name_key = str(sub.course_name or "").strip().lower()
        if name_key:
            by_name.setdefault((semester.id, name_key), []).append(sub)

    matched_ids: set[int] = set()
    synced_subjects: list[Subject] = []

    for sub_data in calc_subjects:
        raw_code = str(sub_data.get("course_code") or "").strip()
        raw_name = str(sub_data.get("course_name") or "").strip() or "Untitled Subject"
        code_key = raw_code.upper()
        name_key = raw_name.lower()

        target_sub = None
        if code_key:
            candidates = by_code.get((semester.id, code_key), [])
            while candidates:
                cand = candidates.pop(0)
                if cand.id not in matched_ids:
                    target_sub = cand
                    break

        if target_sub is None and not code_key and name_key:
            candidates = by_name.get((semester.id, name_key), [])
            while candidates:
                cand = candidates.pop(0)
                if cand.id not in matched_ids:
                    target_sub = cand
                    break

        if target_sub is not None:
            matched_ids.add(target_sub.id)
            target_sub.user_id = user_id
            target_sub.course_code = raw_code
            target_sub.course_name = raw_name
            target_sub.credits = Decimal("0.00")
            target_sub.marks_obtained = sub_data["marks_obtained"]
            target_sub.max_marks = sub_data["max_marks"]
            target_sub.grade_letter = sub_data["grade_letter"]
            target_sub.grade_point = sub_data["grade_point"]
            target_sub.subject_type = sub_data.get("subject_type", "Theory")
            target_sub.is_pass = sub_data["is_pass"]
            target_sub.is_audit = sub_data["is_audit"]
            synced_subjects.append(target_sub)
        else:
            new_sub = Subject(
                semester_id=semester.id,
                user_id=user_id,
                course_code=raw_code,
                course_name=raw_name,
                credits=Decimal("0.00"),
                marks_obtained=sub_data["marks_obtained"],
                max_marks=sub_data["max_marks"],
                grade_letter=sub_data["grade_letter"],
                grade_point=sub_data["grade_point"],
                subject_type=sub_data.get("subject_type", "Theory"),
                is_pass=sub_data["is_pass"],
                is_audit=sub_data["is_audit"],
            )
            db.session.add(new_sub)
            synced_subjects.append(new_sub)

    for old_sub in existing_subs:
        if old_sub.id not in matched_ids:
            db.session.delete(old_sub)

    db.session.expire(semester, ["subjects"])
    return synced_subjects
