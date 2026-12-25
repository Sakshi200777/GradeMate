"""
Academic Analytics Service (Credit-Free Percentage-Based Method).
Generates rich time-series and categorical data for visual charting,
grade distributions, momentum tracking, subject performance (best & weak),
semester comparisons, and percentage-based performance metrics.
"""

from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.services.gpa_service import (
    ESTIMATED_DISCLAIMER,
    TWO_PLACES,
    calculate_cgpa,
    extract_semester_marks,
)
from app.services.grading_service import get_grade_point, get_grading_scale, get_scale_max


def get_greeting() -> str:
    """Returns dynamic time-based greeting."""
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning"
    elif hour < 17:
        return "Good afternoon"
    else:
        return "Good evening"


def compute_semester_comparison(sem1: Any, sem2: Any) -> dict:
    """
    Computes a comprehensive, side-by-side comparative analysis between two saved semesters
    using Actual Marks Percentage and Estimated SGPA.
    """
    if not sem1 or not sem2:
        return {}

    m1_dec, mx1_dec, pct1_dec, sgpa1_dec = extract_semester_marks(sem1)
    m2_dec, mx2_dec, pct2_dec, sgpa2_dec = extract_semester_marks(sem2)

    sgpa1 = float(sgpa1_dec)
    sgpa2 = float(sgpa2_dec)
    sgpa_diff = round(sgpa2 - sgpa1, 2)

    marks1 = float(m1_dec)
    marks2 = float(m2_dec)
    marks_diff = round(marks2 - marks1, 2)

    max1 = float(mx1_dec)
    max2 = float(mx2_dec)
    max_diff = round(max2 - max1, 2)

    pct1 = float(pct1_dec)
    pct2 = float(pct2_dec)
    pct_diff = round(pct2 - pct1, 2)

    subs1 = getattr(sem1, "subjects", []) or []
    subs2 = getattr(sem2, "subjects", []) or []

    passed1 = getattr(sem1, "passed_count", 0) or 0
    passed2 = getattr(sem2, "passed_count", 0) or 0

    failed1 = getattr(sem1, "failed_count", 0) or 0
    failed2 = getattr(sem2, "failed_count", 0) or 0

    grade_dist1 = Counter([s.grade_letter.strip().upper() for s in subs1 if not getattr(s, "is_audit", False)])
    grade_dist2 = Counter([s.grade_letter.strip().upper() for s in subs2 if not getattr(s, "is_audit", False)])

    if sgpa_diff > 0:
        winner = f"Semester {sem2.semester_number}"
        verdict = f"Semester {sem2.semester_number} outperformed Semester {sem1.semester_number} with a +{sgpa_diff:.2f} higher Estimated SGPA ({pct_diff:+.2f}%)."
        status_color = "success"
    elif sgpa_diff < 0:
        winner = f"Semester {sem1.semester_number}"
        verdict = f"Semester {sem1.semester_number} achieved a +{abs(sgpa_diff):.2f} higher Estimated SGPA than Semester {sem2.semester_number}."
        status_color = "danger"
    else:
        winner = "Equal Performance"
        verdict = f"Both semesters recorded identical Estimated SGPA ({sgpa1:.2f})."
        status_color = "neutral"

    diff_dict = {
        "sgpa": sgpa_diff,
        "marks": marks_diff,
        "max_marks": max_diff,
        "percentage": pct_diff,
        "subjects": len(subs2) - len(subs1),
        "passed": passed2 - passed1,
        "failed": failed2 - failed1,
    }

    return {
        "sem1": {
            "id": getattr(sem1, "id", None),
            "number": sem1.semester_number,
            "semester_number": sem1.semester_number,
            "term": getattr(sem1, "academic_term", None) or f"Semester {sem1.semester_number}",
            "sgpa": sgpa1,
            "marks_obtained": marks1,
            "max_marks": max1,
            "percentage": pct1,
            "subjects_count": len(subs1),
            "passed_count": passed1,
            "failed_count": failed1,
            "grade_dist": dict(grade_dist1),
        },
        "sem2": {
            "id": getattr(sem2, "id", None),
            "number": sem2.semester_number,
            "semester_number": sem2.semester_number,
            "term": getattr(sem2, "academic_term", None) or f"Semester {sem2.semester_number}",
            "sgpa": sgpa2,
            "marks_obtained": marks2,
            "max_marks": max2,
            "percentage": pct2,
            "subjects_count": len(subs2),
            "passed_count": passed2,
            "failed_count": failed2,
            "grade_dist": dict(grade_dist2),
        },
        "diff": diff_dict,
        "delta": diff_dict,
        "verdict": verdict,
        "winner": winner,
        "status_color": status_color,
    }


def detect_weak_subjects(all_courses: list[dict], scale_type: str = "gurugram_10", scale_max: float = 10.0) -> list[dict]:
    """
    Detects and ranks subjects with low marks percentage.
    Clearly separates Failed/Reappear subjects from passed subjects with marginal marks.
    Ranks weakest subjects from lowest percentage to highest.
    """
    weak = []

    for c in all_courses:
        pct_val = c.get("percentage")
        is_fail = not c.get("is_pass", True) or c.get("grade_letter") in ("F", "Ab") or (pct_val is not None and pct_val < 40.0)
        is_marginal = pct_val is not None and pct_val < 60.0

        if is_fail or is_marginal:
            pct_display = f"{pct_val:.1f}%" if pct_val is not None else "N/A"
            marks_display = (
                f"{c['marks_obtained']:.1f} / {c['max_marks']:.0f}"
                if c.get("marks_obtained") is not None
                else "N/A"
            )

            if is_fail:
                severity = "critical"
                status_label = "Failed / Reappear"
                reason = (
                    f"Score ({pct_display}) fell below the passing threshold (40.0%), "
                    "reducing your overall marks percentage and CGPA."
                )
                suggestion = (
                    "Register for the upcoming university reappear examination to clear this "
                    "subject and improve your overall marks percentage."
                )
            elif pct_val is not None and pct_val < 50.0:
                severity = "warning"
                status_label = "Marginal Pass"
                reason = (
                    f"Low marks percentage ({pct_display}) pulls down "
                    "your semester SGPA and cumulative CGPA."
                )
                needed_marks = max(10, int(round(55.0 - pct_val)))
                suggestion = (
                    f"Target scoring at least +{needed_marks} marks in internal assessments and end-semester "
                    "evaluations to raise your percentage."
                )
            else:
                severity = "moderate"
                status_label = "Below Cohort Average"
                reason = (
                    f"Marks percentage ({pct_display}) "
                    "is below your target average; represents a key opportunity for SGPA growth."
                )
                suggestion = (
                    "Review previous examination patterns and focus on core problem-solving modules "
                    "to push future marks into 75%+."
                )

            weak.append({
                **c,
                "is_failed": is_fail,
                "severity": severity,
                "status_label": status_label,
                "marks_display": marks_display,
                "percentage_display": pct_display,
                "reason": reason,
                "suggestion": suggestion,
            })

    # Rank weakest first: Critical (Failed) first, then lowest marks percentage ascending
    weak.sort(key=lambda x: (
        0 if x["is_failed"] else 1,
        x.get("percentage") if x.get("percentage") is not None else 100.0,
    ))
    return weak


def track_grade_improvements(sorted_semesters: list[Any], scale_type: str = "gurugram_10") -> list[dict]:
    """
    Identifies subjects that a student retakes or appears in across semesters
    (e.g., cleared backlog, re-evaluation, or repeated course code).
    Compares previous vs current grade, marks delta, grade point delta, and improvement status.
    """
    grouped_courses: dict[str, list[dict]] = {}

    for sem in sorted_semesters:
        sem_num = getattr(sem, "semester_number", 0)
        term_name = getattr(sem, "academic_term", "") or f"Semester {sem_num}"
        for sub in getattr(sem, "subjects", []):
            if getattr(sub, "is_audit", False):
                continue
            code = (getattr(sub, "course_code", "") or "").strip().upper()
            name = (getattr(sub, "course_name", "") or "").strip()

            key = f"CODE:{code}" if code else f"NAME:{name.lower()}"
            if not code and not name:
                continue

            letter = getattr(sub, "grade_letter", "P").strip().upper()

            raw_marks = getattr(sub, "marks_obtained", None)
            raw_max = getattr(sub, "max_marks", None)
            marks_val = float(raw_marks) if raw_marks is not None else None
            max_val = float(raw_max) if raw_max is not None and float(raw_max) > 0 else 100.0
            pct_val = round((marks_val / max_val * 100.0), 2) if marks_val is not None else None

            is_pass = pct_val >= 40.0 if pct_val is not None else (getattr(sub, "is_pass", letter not in ("F", "Ab")))

            item = {
                "course_name": name,
                "course_code": code,
                "semester_number": sem_num,
                "semester_term": term_name,
                "marks_obtained": marks_val,
                "max_marks": max_val,
                "percentage": pct_val,
                "grade_letter": letter,
                "is_pass": is_pass,
            }
            if key not in grouped_courses:
                grouped_courses[key] = []
            grouped_courses[key].append(item)

    improvements = []
    for _key, items in grouped_courses.items():
        if len(items) >= 2:
            items_sorted = sorted(items, key=lambda x: x["semester_number"])
            prev = items_sorted[0]
            curr = items_sorted[-1]

            prev_pct = prev["percentage"] if prev["percentage"] is not None else 0.0
            curr_pct = curr["percentage"] if curr["percentage"] is not None else 0.0
            marks_diff = round(curr_pct - prev_pct, 2)

            if (not prev["is_pass"] and curr["is_pass"]) or marks_diff > 0:
                status = "Improved"
                status_color = "success"
                status_badge = "success"
            elif marks_diff < 0:
                status = "Declined"
                status_color = "danger"
                status_badge = "danger"
            else:
                status = "Unchanged"
                status_color = "neutral"
                status_badge = "neutral"

            improvements.append({
                "course_code": curr["course_code"] or prev["course_code"] or "-",
                "course_name": curr["course_name"] or prev["course_name"],
                "previous_attempt": prev,
                "current_attempt": curr,
                "marks_diff": marks_diff,
                "status": status,
                "status_color": status_color,
                "status_badge": status_badge,
            })

    return improvements


def track_backlogs(sorted_semesters: list[Any], scale_type: str = "gurugram_10") -> dict:
    """
    Detects all failed/reappear subjects (is_pass == False or grade 'F'/'Ab').
    Tracks whether each backlog was cleared in a subsequent semester or remains pending.
    Returns counts and itemized backlog records.
    """
    failed_items = []
    passed_by_sem: dict[int, list[dict]] = {}

    for sem in sorted_semesters:
        sem_num = getattr(sem, "semester_number", 0)
        passed_by_sem[sem_num] = []
        for sub in getattr(sem, "subjects", []):
            if getattr(sub, "is_audit", False):
                continue
            code = (getattr(sub, "course_code", "") or "").strip().upper()
            name = (getattr(sub, "course_name", "") or "").strip()
            letter = getattr(sub, "grade_letter", "P").strip().upper()

            raw_marks = getattr(sub, "marks_obtained", None)
            raw_max = getattr(sub, "max_marks", None)
            marks_val = float(raw_marks) if raw_marks is not None else None
            max_val = float(raw_max) if raw_max is not None and float(raw_max) > 0 else 100.0
            pct_val = round((marks_val / max_val * 100.0), 2) if marks_val is not None else None

            is_pass = pct_val >= 40.0 if pct_val is not None else (getattr(sub, "is_pass", letter not in ("F", "Ab")))

            item = {
                "course_name": name,
                "course_code": code,
                "semester_number": sem_num,
                "term_name": getattr(sem, "academic_term", "") or f"Semester {sem_num}",
                "marks_obtained": marks_val,
                "max_marks": max_val,
                "percentage": pct_val,
                "grade_letter": letter,
                "is_pass": is_pass,
            }

            if not is_pass or letter in ("F", "Ab"):
                failed_items.append(item)
            else:
                passed_by_sem[sem_num].append(item)

    backlog_records = []
    total_count = len(failed_items)
    pending_count = 0
    cleared_count = 0

    for f in failed_items:
        f_sem = f["semester_number"]
        f_code = f["course_code"]
        f_name = f["course_name"].lower()

        cleared_record = None
        for later_sem, pass_list in passed_by_sem.items():
            if later_sem > f_sem:
                for p in pass_list:
                    if (f_code and p["course_code"] == f_code) or (not f_code and p["course_name"].lower() == f_name):
                        cleared_record = p
                        break
            if cleared_record:
                break

        if cleared_record:
            cleared_count += 1
            status = "Cleared"
            status_badge = "success"
            cleared_info = (
                f"Cleared in Semester {cleared_record['semester_number']} "
                f"with Grade {cleared_record['grade_letter']}"
            )
        else:
            pending_count += 1
            status = "Pending Backlog"
            status_badge = "danger"
            cleared_info = "Reappear examination pending"

        backlog_records.append({
            **f,
            "status": status,
            "status_badge": status_badge,
            "is_cleared": bool(cleared_record),
            "cleared_info": cleared_info,
            "cleared_record": cleared_record,
        })

    return {
        "total_count": total_count,
        "pending_count": pending_count,
        "cleared_count": cleared_count,
        "records": backlog_records,
        "items": backlog_records,
    }


def calculate_goal_tracker(
    cgpa_data: dict,
    user: Any = None,
    target_cgpa: float | None = None,
    upcoming_max_marks: float = 400.0,
    scale_max: float = 10.0,
    min_passing_gp: float = 4.0,
    upcoming_credits: float | None = None,
) -> dict:
    """
    Simulates target Estimated CGPA required marks & Estimated SGPA using the
    credit-free percentage-based formula:
    Required Marks = (Target / ScaleMax) * (CurrentMax + UpcomingMax) - CurrentObtained
    Required Estimated SGPA = (Required Marks / UpcomingMax) * ScaleMax
    """
    curr_cgpa = float(cgpa_data.get("cgpa", 0.0) or 0.0)
    curr_obt = float(cgpa_data.get("cumulative_marks_obtained", 0.0) or 0.0)
    curr_max = float(cgpa_data.get("cumulative_max_marks", 0.0) or 0.0)

    if target_cgpa is None:
        raw_target = getattr(user, "target_cgpa", None) if user else None
        target_cgpa = float(raw_target) if raw_target is not None else 8.5

    target_cgpa = round(float(target_cgpa), 2)
    up_max = float(upcoming_max_marks or 0.0)
    if up_max <= 0 and upcoming_credits is not None:
        up_max = max(100.0, float(upcoming_credits) * 20.0)
    if up_max <= 0:
        up_max = 400.0

    if curr_max <= 0:
        s_req = target_cgpa
        req_marks = round((target_cgpa / scale_max) * up_max, 1)
    else:
        from decimal import Decimal, ROUND_HALF_UP
        d_target = Decimal(str(target_cgpa))
        d_scale = Decimal(str(scale_max))
        d_curr_max = Decimal(str(curr_max))
        d_up_max = Decimal(str(up_max))
        d_curr_obt = Decimal(str(curr_obt))
        d_req_marks = ((d_target / d_scale) * (d_curr_max + d_up_max)) - d_curr_obt
        d_s_req = (d_req_marks / d_up_max) * d_scale
        req_marks = float(d_req_marks)
        s_req = float(d_s_req)

    from decimal import Decimal, ROUND_HALF_UP
    s_req_rounded = float(Decimal(str(s_req)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    req_marks_rounded = round(max(0.0, req_marks), 1)
    req_pct_rounded = float(Decimal(str(max(0.0, (req_marks / up_max) * 100.0))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    if s_req <= min_passing_gp:
        feasibility = "Guaranteed"
        feasibility_color = "success"
        feasibility_badge = "success"
        feasibility_description = (
            f"Target already secured! Even scoring minimum passing marks (40% / {min_passing_gp:.1f} Est. SGPA), "
            f"your cumulative Estimated CGPA will remain at or above {target_cgpa:.2f}."
        )
    elif s_req <= scale_max:
        feasibility = "Feasible"
        feasibility_color = "info"
        feasibility_badge = "info"
        feasibility_description = (
            f"Achievable: score {req_marks_rounded:.1f} / {up_max:.0f} marks ({req_pct_rounded:.2f}%, "
            f"Estimated SGPA {s_req_rounded:.2f} / {scale_max:.1f}) in your upcoming semester."
        )
    else:
        feasibility = "Challenging / Impossible"
        feasibility_color = "danger"
        feasibility_badge = "danger"
        feasibility_description = (
            f"Reaching {target_cgpa:.2f} in one {up_max:.0f}-mark semester requires "
            f"{req_marks_rounded:.1f}/{up_max:.0f} marks (Est. SGPA {s_req_rounded:.2f}), exceeding {scale_max:.1f}. "
            "Spread this target across multiple upcoming semesters."
        )

    progress_pct = 0.0
    if target_cgpa > 0:
        progress_pct = min(100.0, max(0.0, round((curr_cgpa / target_cgpa) * 100, 1)))

    return {
        "current_cgpa": curr_cgpa,
        "current_marks_obtained": curr_obt,
        "current_max_marks": curr_max,
        "target_cgpa": target_cgpa,
        "upcoming_max_marks": up_max,
        "required_sgpa": s_req_rounded,
        "required_marks": req_marks_rounded,
        "required_percentage": req_pct_rounded,
        "raw_required_sgpa": s_req,
        "feasibility": feasibility,
        "feasibility_color": feasibility_color,
        "feasibility_badge": feasibility_badge,
        "feasibility_description": feasibility_description,
        "progress_percentage": progress_pct,
        "scale_max": scale_max,
        "min_passing_gp": min_passing_gp,
        "formula": "ReqMarks = (Target / 10) × (CurrentMax + UpcomingMax) − CurrentObtained",
    }


def generate_semester_trends(sorted_semesters: list[Any], cgpa_data: dict, scale_max: float = 10.0) -> dict:
    """
    Computes multi-semester trends including Estimated SGPA, progressive Estimated CGPA,
    Actual Marks Percentages, consecutive semester deltas, and peak/lowest terms.
    """
    labels = []
    sgpas = []
    cgpas = []
    marks_percentages = []
    deltas = []

    for i, item in enumerate(cgpa_data.get("trend", [])):
        labels.append(f"Sem {item['semester_number']}")
        sgpas.append(round(float(item["sgpa"]), 2))
        cgpas.append(round(float(item["cgpa"]), 2))
        marks_percentages.append(round(float(item.get("marks_percentage", 0) or 0), 2))

        if i > 0:
            prev_sgpa = sgpas[i - 1]
            curr_sgpa = sgpas[i]
            diff = round(curr_sgpa - prev_sgpa, 2)
            prev_pct = marks_percentages[i - 1]
            curr_pct = marks_percentages[i]
            pct_diff = round(curr_pct - prev_pct, 2)
            deltas.append({
                "from_semester": cgpa_data["trend"][i - 1]["semester_number"],
                "to_semester": item["semester_number"],
                "sgpa_delta": diff,
                "marks_delta": pct_diff,
                "is_positive": diff >= 0,
            })

    highest_sem = None
    lowest_sem = None
    if cgpa_data.get("trend"):
        best_item = max(cgpa_data["trend"], key=lambda t: float(t["sgpa"]))
        highest_sem = {
            "semester_number": best_item["semester_number"],
            "term": best_item.get("academic_term") or f"Semester {best_item['semester_number']}",
            "sgpa": round(float(best_item["sgpa"]), 2),
            "percentage": round(float(best_item.get("marks_percentage", 0) or 0), 2),
            "marks_obtained": float(best_item.get("marks_obtained", 0) or 0),
            "max_marks": float(best_item.get("max_marks", 0) or 0),
        }
        low_item = min(cgpa_data["trend"], key=lambda t: float(t["sgpa"]))
        lowest_sem = {
            "semester_number": low_item["semester_number"],
            "term": low_item.get("academic_term") or f"Semester {low_item['semester_number']}",
            "sgpa": round(float(low_item["sgpa"]), 2),
            "percentage": round(float(low_item.get("marks_percentage", 0) or 0), 2),
            "marks_obtained": float(low_item.get("marks_obtained", 0) or 0),
            "max_marks": float(low_item.get("max_marks", 0) or 0),
        }

    return {
        "labels": labels,
        "sgpas": sgpas,
        "cgpas": cgpas,
        "marks_percentages": marks_percentages,
        "deltas": deltas,
        "highest_semester": highest_sem,
        "lowest_semester": lowest_sem,
        "latest_sgpa": sgpas[-1] if sgpas else 0.0,
    }


def generate_academic_performance_analysis(
    sorted_semesters: list[Any],
    cgpa_data: dict,
    all_courses: list[dict],
    weak_subjects: list[dict],
    backlogs: dict,
    scale_type: str = "gurugram_10",
    scale_max: float = 10.0,
) -> dict:
    """
    Intelligent historical audit evaluating overall performance,
    top academic strengths, and pinpointed academic weaknesses.
    """
    curr_cgpa = float(cgpa_data.get("cgpa", 0.0) or 0.0)
    pending_backlogs = backlogs.get("pending_count", 0)

    # 1. Overall Performance Evaluation
    if not sorted_semesters:
        overall_status = "No Records Yet"
        status_theme = "neutral"
        narrative = "Add semester records to generate an automated academic audit and performance diagnostic."
    elif pending_backlogs > 0:
        overall_status = "Needs Immediate Attention"
        status_theme = "danger"
        narrative = (
            f"You have {pending_backlogs} pending subject reappear{'s' if pending_backlogs > 1 else ''}. "
            "Clearing these subjects and improving scores will immediately elevate your actual marks percentage and Estimated CGPA."
        )
    elif curr_cgpa >= (scale_max * 0.85):
        overall_status = "Outstanding (Distinction)"
        status_theme = "success"
        narrative = (
            "Exceptional academic performance maintained consistently across all evaluated semesters, "
            "reflecting high-tier mastery across coursework."
        )
    elif curr_cgpa >= (scale_max * 0.70):
        overall_status = "Consistent (First Class)"
        status_theme = "info"
        narrative = (
            "Strong, reliable First Class standing with consistent marks percentages across recorded semesters."
        )
    elif curr_cgpa >= (scale_max * 0.50):
        overall_status = "Steady (Second Class)"
        status_theme = "warning"
        narrative = (
            "Passing requirements are fulfilled across terms, with solid scope to improve overall marks percentage."
        )
    else:
        overall_status = "Academic Warning"
        status_theme = "danger"
        narrative = (
            "Estimated CGPA requires strategic intervention and focused study planning to raise marks above graduation thresholds."
        )

    strengths = []
    top_courses = sorted(
        [c for c in all_courses if c.get("is_pass", True) and (c.get("percentage") or 0.0) >= 80.0],
        key=lambda c: (c.get("percentage") or 0.0, c.get("marks_obtained") or 0.0),
        reverse=True,
    )
    if top_courses:
        best_c = top_courses[0]
        pct_text = (
            f" ({best_c['percentage']:.1f}% marks)"
            if best_c.get("percentage") is not None
            else ""
        )
        strengths.append({
            "title": f"Top Subject Mastery: {best_c['course_name']}",
            "description": (
                f"Scored {best_c['marks_obtained']:.1f}/{best_c['max_marks']:.0f} marks"
                f"{pct_text} in Semester {best_c['semester_number']}."
                if best_c.get("marks_obtained") is not None
                else f"Top marks in Semester {best_c['semester_number']}."
            ),
            "badge": "Top Course",
            "type": "course",
        })
        if len(top_courses) > 1:
            second_c = top_courses[1]
            marks_text = (
                f" with {second_c['marks_obtained']:.1f}/{second_c['max_marks']:.0f} marks ({second_c['percentage']:.1f}%)"
                if second_c.get("marks_obtained") is not None and second_c.get("percentage") is not None
                else ""
            )
            strengths.append({
                "title": f"High Distinction: {second_c['course_name']}",
                "description": (
                    f"Strong performance{marks_text} "
                    f"in Semester {second_c['semester_number']}."
                ),
                "badge": "Excellence",
                "type": "course",
            })

    if sorted_semesters:
        best_sem = max(sorted_semesters, key=lambda s: float(extract_semester_marks(s)[3]))
        b_obt, b_max, b_pct, b_sgpa = extract_semester_marks(best_sem)
        strengths.append({
            "title": f"Peak Academic Term: Semester {best_sem.semester_number}",
            "description": (
                f"Attained maximum Estimated SGPA of {float(b_sgpa):.2f}/{scale_max:.1f} "
                f"({float(b_pct):.2f}% &bull; {float(b_obt):.0f}/{float(b_max):.0f} marks)."
            ),
            "badge": "Peak Term",
            "type": "semester",
        })

    weaknesses = []
    if pending_backlogs > 0:
        backlog_names = ", ".join([
            f"{b['course_name']} (Sem {b['semester_number']})"
            for b in backlogs.get("records", [])
            if not b.get("is_cleared", False)
        ][:3])
        weaknesses.append({
            "title": f"{pending_backlogs} Active Reappear{'s' if pending_backlogs > 1 else ''} Recorded",
            "description": (
                f"Pending subjects: {backlog_names}. Low scores in these papers pull down your overall marks percentage and Estimated CGPA."
            ),
            "severity": "critical",
        })

    for i in range(1, len(sorted_semesters)):
        prev_sem = sorted_semesters[i - 1]
        curr_sem = sorted_semesters[i]
        p_sgpa = float(extract_semester_marks(prev_sem)[3])
        c_sgpa = float(extract_semester_marks(curr_sem)[3])
        diff = c_sgpa - p_sgpa
        if diff <= -0.75:
            weaknesses.append({
                "title": f"Performance Dip in Semester {curr_sem.semester_number}",
                "description": (
                    f"Estimated SGPA decreased by {abs(diff):.2f} points (from {p_sgpa:.2f} to {c_sgpa:.2f})."
                ),
                "severity": "warning",
            })

    marginal_courses = [w for w in weak_subjects if not w.get("is_failed", False)]
    if marginal_courses:
        lowest_pass = marginal_courses[0]
        weaknesses.append({
            "title": f"Marginal Performance in {lowest_pass['course_name']}",
            "description": (
                f"Scored {lowest_pass.get('percentage') or 0.0:.1f}% marks ({lowest_pass['grade_letter']}) "
                f"in Semester {lowest_pass['semester_number']}."
            ),
            "severity": "moderate",
        })

    return {
        "overall_status": overall_status,
        "status_theme": status_theme,
        "narrative": narrative,
        "strengths": strengths,
        "weaknesses": weaknesses,
    }


def generate_personalized_recommendations(
    cgpa_data: dict,
    weak_subjects: list[dict],
    backlogs: dict,
    trend_data: dict,
    target_cgpa: float | None = None,
    scale_max: float = 10.0,
) -> list[dict]:
    """
    Synthesizes intelligent, data-driven recommendations tailored to student's exact record.
    Each item contains Reason, Relevant Subject/Semester, Suggested Action, and Priority Level.
    """
    recs = []

    # 1. Backlogs (High Priority)
    pending_backlogs = [b for b in backlogs.get("records", []) if not b.get("is_cleared", False)]
    for b in pending_backlogs[:2]:
        recs.append({
            "title": f"Clear Reappear: {b['course_name']}",
            "priority": "High",
            "priority_badge": "danger",
            "subject_or_term": f"{b['course_name']} ({b['course_code'] or 'Course'} • Semester {b['semester_number']})",
            "reason": (
                f"Grade {b['grade_letter']} with {b['marks_obtained'] or 0.0:.1f}/{b['max_marks'] or 100:.0f} marks "
                f"lowers your overall marks percentage and Estimated CGPA."
            ),
            "action": (
                "Register for the upcoming university reappear exam and target 40%+ marks "
                "to clear this subject."
            ),
            "icon": "alert-circle",
        })

    # 2. Target CGPA Strategy (High / Medium Priority)
    curr_cgpa = float(cgpa_data.get("cgpa", 0.0) or 0.0)
    if target_cgpa and target_cgpa > curr_cgpa:
        gap = round(target_cgpa - curr_cgpa, 2)
        recs.append({
            "title": f"Target Estimated CGPA Strategy ({target_cgpa:.2f} Goal)",
            "priority": "Medium" if gap <= 1.0 else "High",
            "priority_badge": "info" if gap <= 1.0 else "warning",
            "subject_or_term": "Upcoming Academic Semesters",
            "reason": (
                f"Your current Estimated CGPA is {curr_cgpa:.2f} / {scale_max:.1f}. A {gap:+.2f} gap remains "
                f"to reach your goal of {target_cgpa:.2f}."
            ),
            "action": (
                "Aim for higher marks percentages (80%+) in upcoming semesters and use the What-If Planner "
                "to calculate exact required marks."
            ),
            "icon": "target",
        })

    # 3. Low-Scoring Subject Improvement (Medium Priority)
    marginal_weak = [w for w in weak_subjects if not w.get("is_failed", False)]
    if marginal_weak:
        hc = marginal_weak[0]
        recs.append({
            "title": f"Boost Marks in {hc['course_name']}",
            "priority": "Medium",
            "priority_badge": "warning",
            "subject_or_term": f"{hc['course_name']} (Semester {hc['semester_number']})",
            "reason": (
                f"Scored Grade {hc['grade_letter']} ({hc.get('percentage_display', 'N/A')}) which lowered this semester's "
                "percentage-based Estimated SGPA."
            ),
            "action": (
                "Allocate focused revision time to weak topics and internal assessments to push future scores into 80%+."
            ),
            "icon": "book-open",
        })

    # 4. Momentum Preservation (Low Priority)
    if trend_data.get("highest_semester"):
        best_sem = trend_data["highest_semester"]
        recs.append({
            "title": "Sustain Peak Semester Habits",
            "priority": "Low",
            "priority_badge": "neutral",
            "subject_or_term": f"Lessons from Semester {best_sem['semester_number']} ({best_sem['sgpa']:.2f} Est. SGPA)",
            "reason": (
                f"You achieved peak performance of {best_sem['sgpa']:.2f} Estimated SGPA "
                f"({best_sem.get('percentage', 0.0):.2f}% actual marks) in Semester {best_sem['semester_number']}."
            ),
            "action": (
                "Replicate the study schedule, note-taking methods, and exam pacing that contributed to your best semester."
            ),
            "icon": "trending-up",
        })

    return recs


def calculate_yearwise_performance(
    sorted_semesters: list[Any],
    scale_type: str = "gurugram_10",
    scale_max: float = 10.0,
) -> dict:
    """
    Groups saved semesters into academic years (Year 1: Sem 1-2, Year 2: Sem 3-4,
    Year 3: Sem 5-6, Year 4: Sem 7-8) and calculates Percentage-Based Year-wise Estimated SGPA
    and Cumulative Estimated CGPA using Obtained Marks / Maximum Marks * 10.
    """
    semesters_by_num: dict[int, list[Any]] = {}
    max_sem_num = 0
    for sem in sorted_semesters:
        try:
            sem_num = int(getattr(sem, "semester_number", 0) or 0)
        except Exception:
            sem_num = 0
        if sem_num >= 1:
            if sem_num not in semesters_by_num:
                semesters_by_num[sem_num] = [sem]
            if sem_num > max_sem_num:
                max_sem_num = sem_num

    max_year = max(4, (max_sem_num - 1) // 2 + 1) if max_sem_num > 0 else 4
    scale_max_dec = Decimal(str(scale_max or 10.0))

    years = []
    cum_marks = Decimal("0.00")
    cum_max = Decimal("0.00")

    def _build_sem_slot(sem_number: int) -> tuple[dict, Decimal, Decimal, bool]:
        matching = semesters_by_num.get(sem_number, [])
        if not matching:
            return (
                {
                    "semester_number": sem_number,
                    "is_recorded": False,
                    "academic_term": f"Semester {sem_number}",
                    "sgpa": None,
                    "marks_obtained": None,
                    "max_marks": None,
                    "marks_percentage": None,
                },
                Decimal("0.00"),
                Decimal("0.00"),
                False,
            )

        primary_sem = matching[0]
        obt, mx, pct, sgpa = extract_semester_marks(primary_sem, scale_name=scale_type)
        return (
            {
                "semester_number": sem_number,
                "is_recorded": True,
                "semester_id": getattr(primary_sem, "id", None),
                "academic_term": getattr(primary_sem, "academic_term", None) or f"Semester {sem_number}",
                "sgpa": float(sgpa),
                "marks_obtained": float(obt),
                "max_marks": float(mx),
                "marks_percentage": float(pct),
            },
            obt,
            mx,
            True,
        )

    for year_num in range(1, max_year + 1):
        sem_a_num = 2 * year_num - 1
        sem_b_num = 2 * year_num

        sem1_info, m1, mx1, rec1 = _build_sem_slot(sem_a_num)
        sem2_info, m2, mx2, rec2 = _build_sem_slot(sem_b_num)

        recorded_count = int(rec1) + int(rec2)
        has_records = recorded_count > 0

        year_obt = m1 + m2
        year_max = mx1 + mx2

        if has_records:
            cum_marks += year_obt
            cum_max += year_max

        if recorded_count == 2:
            status = "Completed"
            status_badge = "success"
        elif recorded_count == 1:
            status = "Partially Completed"
            status_badge = "warning"
        else:
            status = "Not Recorded"
            status_badge = "neutral"

        if has_records:
            if year_max > Decimal("0.00"):
                year_pct = float(((year_obt / year_max) * Decimal("100.00")).quantize(TWO_PLACES, rounding=ROUND_HALF_UP))
                year_sgpa = float(((year_obt / year_max) * scale_max_dec).quantize(TWO_PLACES, rounding=ROUND_HALF_UP))
            else:
                year_pct = 0.0
                year_sgpa = 0.0

            if cum_max > Decimal("0.00"):
                cum_cgpa = float(((cum_marks / cum_max) * scale_max_dec).quantize(TWO_PLACES, rounding=ROUND_HALF_UP))
            else:
                cum_cgpa = year_sgpa
        else:
            year_pct = None
            year_sgpa = None
            cum_cgpa = None

        years.append({
            "year_number": year_num,
            "label": f"Year {year_num}",
            "semester_range": f"Semesters {sem_a_num} & {sem_b_num}",
            "sem1": sem1_info,
            "sem2": sem2_info,
            "has_records": has_records,
            "recorded_semesters_count": recorded_count,
            "status": status,
            "status_badge": status_badge,
            "total_marks_obtained": float(year_obt),
            "total_max_marks": float(year_max),
            "marks_percentage": year_pct,
            "year_sgpa": year_sgpa,
            "cumulative_cgpa": cum_cgpa,
            "cumulative_marks_obtained": float(cum_marks) if has_records else 0.0,
            "cumulative_max_marks": float(cum_max) if has_records else 0.0,
        })

    active_years = [y for y in years if y["has_records"] and y["year_sgpa"] is not None]
    best_year = (
        max(active_years, key=lambda y: (y["year_sgpa"], y["total_max_marks"], y["year_number"]))
        if active_years
        else None
    )
    lowest_year = (
        min(active_years, key=lambda y: (y["year_sgpa"], -y["year_number"]))
        if active_years
        else None
    )
    highest_year_sgpa = best_year["year_sgpa"] if best_year else None

    deltas = []
    for i in range(1, len(active_years)):
        prev_y = active_years[i - 1]
        curr_y = active_years[i]
        sgpa_delta = round(curr_y["year_sgpa"] - prev_y["year_sgpa"], 2)
        cgpa_delta = round(curr_y["cumulative_cgpa"] - prev_y["cumulative_cgpa"], 2)
        imp_pct = (
            round(((curr_y["year_sgpa"] - prev_y["year_sgpa"]) / prev_y["year_sgpa"]) * 100.0, 1)
            if prev_y["year_sgpa"] > 0
            else None
        )
        deltas.append({
            "from_year": prev_y["year_number"],
            "to_year": curr_y["year_number"],
            "sgpa_delta": sgpa_delta,
            "cgpa_delta": cgpa_delta,
            "improvement_pct": imp_pct,
            "is_positive": sgpa_delta >= 0,
        })

    overall_sgpa_delta = None
    overall_cgpa_delta = None
    overall_improvement_pct = None
    if len(active_years) >= 2:
        first_y = active_years[0]
        latest_y = active_years[-1]
        overall_sgpa_delta = round(latest_y["year_sgpa"] - first_y["year_sgpa"], 2)
        overall_cgpa_delta = round(latest_y["cumulative_cgpa"] - first_y["cumulative_cgpa"], 2)
        if first_y["year_sgpa"] > 0:
            overall_improvement_pct = round(
                ((latest_y["year_sgpa"] - first_y["year_sgpa"]) / first_y["year_sgpa"]) * 100.0,
                1,
            )

    insight = None
    if len(active_years) == 1:
        y = active_years[0]
        if y["status"] == "Partially Completed":
            missing_sem = y["sem2"]["semester_number"] if not y["sem2"]["is_recorded"] else y["sem1"]["semester_number"]
            insight = (
                f"Year {y['year_number']} is currently Partially Completed (Semester {missing_sem} not recorded), "
                f"with a {y['year_sgpa']:.2f} Year-wise Estimated CGPA ({y['marks_percentage'] or 0:.2f}%)."
            )
        else:
            insight = (
                f"Year {y['year_number']} is Completed with {y['year_sgpa']:.2f} Year-wise Estimated CGPA "
                f"({y['total_marks_obtained']:.0f}/{y['total_max_marks']:.0f} marks • {y['marks_percentage'] or 0:.2f}%)."
            )
    elif len(active_years) >= 2:
        latest_delta = deltas[-1]
        prev_num = latest_delta["from_year"]
        curr_num = latest_delta["to_year"]
        diff = latest_delta["sgpa_delta"]
        pct = latest_delta["improvement_pct"]
        pct_text = f" ({pct:+.1f}%)" if pct is not None else ""
        curr_obj = active_years[-1]
        partial_note = " (partially completed)" if curr_obj["status"] == "Partially Completed" else ""
        if diff > 0:
            insight = (
                f"Your Year {curr_num}{partial_note} performance improved compared to Year {prev_num} "
                f"by +{diff:.2f} Estimated SGPA{pct_text}."
            )
        elif diff < 0:
            insight = (
                f"Your Year {curr_num}{partial_note} Estimated SGPA is {abs(diff):.2f} points lower{pct_text} "
                f"compared to Year {prev_num}."
            )
        else:
            insight = (
                f"Your Year {curr_num}{partial_note} maintained identical Estimated SGPA ({curr_obj['year_sgpa']:.2f}) "
                f"to Year {prev_num}."
            )

    return {
        "years": years,
        "active_years_count": len(active_years),
        "best_year": best_year,
        "lowest_year": lowest_year,
        "highest_year_sgpa": highest_year_sgpa,
        "deltas": deltas,
        "overall_sgpa_delta": overall_sgpa_delta,
        "overall_cgpa_delta": overall_cgpa_delta,
        "overall_improvement_pct": overall_improvement_pct,
        "insight": insight,
        "scale_max": scale_max,
        "chart": {
            "labels": [y["label"] for y in years],
            "year_sgpas": [y["year_sgpa"] for y in years],
            "cumulative_cgpas": [y["cumulative_cgpa"] for y in years],
            "percentages": [y["marks_percentage"] for y in years],
            "statuses": [y["status"] for y in years],
            "scale_max": scale_max,
        },
    }


def generate_analytics_data(semesters: list[Any], user: Any = None) -> dict:
    """
    Computes comprehensive analytics payload for academic dashboard, interactive charts,
    and longitudinal performance reports.
    Uses user-configured grading scale (defaulting to Gurugram University 10-point CBCS).
    """
    sorted_semesters = sorted(semesters, key=lambda s: getattr(s, "semester_number", 0))
    scale_type = getattr(user, "grading_scale", "gurugram_10") if user else "gurugram_10"
    scale_obj = get_grading_scale(scale_type)
    max_scale = float(scale_obj.get("max_points", Decimal("10.00")))

    # Marks-based cumulative calculations
    cgpa_data = calculate_cgpa(sorted_semesters, scale_name=scale_type)

    # 1. Timeline trend data (SGPA vs Progressive CGPA)
    labels = []
    sgpas = []
    cgpas = []

    for item in cgpa_data["trend"]:
        labels.append(f"Sem {item['semester_number']}")
        sgpas.append(round(float(item["sgpa"]), 2))
        cgpas.append(round(float(item["cgpa"]), 2))

    # 2. Grade distribution & subject extraction across all recorded subjects
    grade_counter = Counter()
    total_evaluated_subjects = 0
    total_passed = 0
    total_failed = 0
    all_courses = []
    subjects_by_grade = {}

    for sem in sorted_semesters:
        term_name = getattr(sem, "academic_term", "") or f"Semester {sem.semester_number}"
        for sub in getattr(sem, "subjects", []):
            letter = getattr(sub, "grade_letter", "P").strip().upper()
            raw_marks = getattr(sub, "marks_obtained", None)
            raw_max = getattr(sub, "max_marks", None)
            marks_val = float(raw_marks) if raw_marks is not None else None
            max_val = float(raw_max) if raw_max is not None and float(raw_max) > 0 else 100.0

            pct_val = round((marks_val / max_val * 100.0), 2) if marks_val is not None else None

            is_audit = bool(getattr(sub, "is_audit", False))
            is_pass = getattr(sub, "is_pass", None)
            if is_pass is None:
                is_pass = (pct_val >= 40.0) if pct_val is not None else (letter not in ("F", "Ab"))

            course_info = {
                "id": getattr(sub, "id", None),
                "course_name": getattr(sub, "course_name", "Subject"),
                "course_code": getattr(sub, "course_code", "") or f"CS{sem.semester_number}0{len(all_courses) + 1}",
                "marks_obtained": marks_val,
                "max_marks": max_val,
                "percentage": pct_val,
                "grade_letter": letter,
                "is_audit": is_audit,
                "is_pass": is_pass,
                "semester_number": sem.semester_number,
                "semester_term": term_name,
            }

            if not is_audit:
                grade_counter[letter] += 1
                total_evaluated_subjects += 1
                if is_pass:
                    total_passed += 1
                else:
                    total_failed += 1

                if letter not in subjects_by_grade:
                    subjects_by_grade[letter] = []
                subjects_by_grade[letter].append(course_info)

                all_courses.append(course_info)

    # Canonical order & professional color palette for active scale
    if max_scale == 10.0 or scale_type in ("gurugram_10", "ugc_10"):
        canonical_order = ["O", "A+", "A", "B+", "B", "C", "P", "F"]
        grade_colors = {
            "O": "#8b5cf6",    # Electric Purple / Violet
            "A+": "#06b6d4",   # Cyan
            "A": "#10b981",    # Emerald Green
            "B+": "#3b82f6",   # Royal Blue
            "B": "#6366f1",    # Indigo
            "C": "#f59e0b",    # Amber
            "P": "#ea580c",    # Orange
            "F": "#ef4444",    # Rose Red
            "Ab": "#64748b",   # Slate Gray
        }
    else:
        canonical_order = ["A+", "A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D+", "D", "F"]
        grade_colors = {
            "A+": "#8b5cf6",
            "A": "#06b6d4",
            "A-": "#10b981",
            "B+": "#3b82f6",
            "B": "#6366f1",
            "B-": "#a855f7",
            "C+": "#ec4899",
            "C": "#f59e0b",
            "C-": "#d97706",
            "D+": "#ea580c",
            "D": "#c2410c",
            "F": "#ef4444",
            "Ab": "#64748b",
        }

    distribution_labels = []
    distribution_counts = []
    distribution_colors = []
    distribution_percentages = []

    for g in canonical_order:
        if grade_counter[g] > 0:
            count = grade_counter[g]
            pct = round((count / total_evaluated_subjects * 100), 1) if total_evaluated_subjects > 0 else 0.0
            distribution_labels.append(g)
            distribution_counts.append(count)
            distribution_colors.append(grade_colors.get(g, "#64748b"))
            distribution_percentages.append(pct)

    # Any remaining non-canonical grades (e.g. Ab, O+)
    for g, count in grade_counter.items():
        if g not in canonical_order and count > 0:
            pct = round((count / total_evaluated_subjects * 100), 1) if total_evaluated_subjects > 0 else 0.0
            distribution_labels.append(g)
            distribution_counts.append(count)
            distribution_colors.append(grade_colors.get(g, "#94a3b8"))
            distribution_percentages.append(pct)

    pass_percentage = round((total_passed / total_evaluated_subjects * 100), 1) if total_evaluated_subjects > 0 else 0.0

    # 3. Subject Performance: Best Performing and Comprehensive Weak Subject Audit (ranked purely by marks percentage)
    courses_by_performance = sorted(
        all_courses,
        key=lambda c: (c["percentage"] if c["percentage"] is not None else -1.0, c["marks_obtained"] or 0.0),
        reverse=True,
    )
    best_subjects = courses_by_performance[:5] if courses_by_performance else []

    # Diagnostic Weak Subject Audit (ranked weakest to strongest, separated failed vs marginal)
    weak_subjects_audit = detect_weak_subjects(all_courses, scale_type=scale_type, scale_max=max_scale)

    # 4. Grade Improvement & Backlog Tracking
    grade_improvements = track_grade_improvements(sorted_semesters)
    backlogs_tracker = track_backlogs(sorted_semesters)

    # 5. Multi-Semester Longitudinal Trends & Year-wise Academic Performance
    semester_trends = generate_semester_trends(sorted_semesters, cgpa_data, scale_max=max_scale)
    yearwise_data = calculate_yearwise_performance(
        sorted_semesters, scale_type=scale_type, scale_max=max_scale
    )

    # Momentum & Highlights
    momentum = 0.0
    if len(sgpas) >= 2:
        momentum = round(sgpas[-1] - sgpas[-2], 2)

    best_sem = semester_trends.get("highest_semester")
    lowest_sem = semester_trends.get("lowest_semester")

    # 6. Default Semester Comparison (e.g. Sem 1 vs Sem 2 or latest vs previous)
    default_comparison = {}
    if len(sorted_semesters) >= 2:
        default_comparison = compute_semester_comparison(sorted_semesters[0], sorted_semesters[-1])
    elif len(sorted_semesters) == 1:
        default_comparison = compute_semester_comparison(sorted_semesters[0], sorted_semesters[0])

    # 7. CGPA Goal Tracker Simulator
    target_cgpa = float(user.target_cgpa) if user and getattr(user, "target_cgpa", None) else None
    current_cgpa_float = float(cgpa_data["cgpa"])
    target_gap = round(target_cgpa - current_cgpa_float, 2) if target_cgpa else None

    goal_tracker = calculate_goal_tracker(
        cgpa_data,
        user=user,
        target_cgpa=target_cgpa,
        upcoming_credits=20.0,
        scale_max=max_scale,
    )

    # 8. Intelligent Academic Performance Audit & Recommendations
    performance_analysis = generate_academic_performance_analysis(
        sorted_semesters,
        cgpa_data,
        all_courses,
        weak_subjects_audit,
        backlogs_tracker,
        scale_type=scale_type,
        scale_max=max_scale,
    )

    recommendations = generate_personalized_recommendations(
        cgpa_data,
        weak_subjects_audit,
        backlogs_tracker,
        semester_trends,
        target_cgpa=target_cgpa,
        scale_max=max_scale,
    )

    # Recent Activity list
    recent_activity = []
    for s in reversed(sorted_semesters):
        updated_val = getattr(s, "updated_at", None)
        if updated_val and hasattr(updated_val, "strftime"):
            date_str = updated_val.strftime("%b %d, %Y")
        else:
            date_str = "Recently added"

        s_obt, s_max, s_pct, s_sgpa = extract_semester_marks(s, scale_name=scale_type)
        recent_activity.append({
            "id": getattr(s, "id", None),
            "semester_number": s.semester_number,
            "academic_term": getattr(s, "academic_term", None) or f"Semester {s.semester_number}",
            "sgpa": float(s_sgpa),
            "marks_obtained": float(s_obt),
            "max_marks": float(s_max),
            "marks_percentage": float(s_pct),
            "passed_count": getattr(s, "passed_count", 0) or 0,
            "failed_count": getattr(s, "failed_count", 0) or 0,
            "courses_count": len(getattr(s, "subjects", [])) if hasattr(s, "subjects") and s.subjects else 0,
            "date": date_str,
        })

    recorded_semesters_count = len(sorted_semesters)
    degree_progress_pct = min(100.0, round((recorded_semesters_count / 8.0) * 100.0, 1))

    # Academic Standing calculation
    if current_cgpa_float >= 8.5:
        academic_standing = "First Class with Distinction (O)"
        standing_badge = "success"
    elif current_cgpa_float >= 6.5:
        academic_standing = "First Class Standing (A/A+)"
        standing_badge = "info"
    elif current_cgpa_float >= 5.0:
        academic_standing = "Second Class Standing (B/B+)"
        standing_badge = "warning"
    elif current_cgpa_float >= 4.0:
        academic_standing = "Pass Standing (P)"
        standing_badge = "neutral"
    else:
        academic_standing = "Awaiting Evaluation"
        standing_badge = "neutral"

    return {
        "greeting": get_greeting(),
        "summary": cgpa_data,
        "scale_name": scale_type,
        "scale_title": scale_obj.get("name", "10-Point Scale"),
        "max_scale": max_scale,
        "scale_max": max_scale,
        "academic_standing": academic_standing,
        "standing_badge": standing_badge,
        "target_cgpa": target_cgpa,
        "target_gap": target_gap,
        "trend": {
            "labels": labels,
            "sgpas": sgpas,
            "cgpas": cgpas,
            "marks_percentages": semester_trends.get("marks_percentages", []),
            "deltas": semester_trends.get("deltas", []),
            "highest_semester": best_sem,
            "lowest_semester": lowest_sem,
            "target": target_cgpa,
        },
        "distribution": {
            "labels": distribution_labels,
            "counts": distribution_counts,
            "colors": distribution_colors,
            "percentages": distribution_percentages,
            "total_courses": total_evaluated_subjects,
            "passed_subjects": total_passed,
            "passed_count": total_passed,
            "failed_subjects": total_failed,
            "failed_count": total_failed,
            "pass_percentage": pass_percentage,
            "by_grade": subjects_by_grade,
            "subjects_by_grade": subjects_by_grade,
        },
        "comparison": default_comparison,
        "subjects": {
            "best": best_subjects,
            "weak": weak_subjects_audit,
            "all": all_courses,
            "all_count": len(all_courses),
        },
        "performance_analysis": performance_analysis,
        "weak_subjects": weak_subjects_audit,
        "grade_improvements": grade_improvements,
        "backlogs": backlogs_tracker,
        "goal_tracker": goal_tracker,
        "recommendations": recommendations,
        "semester_trends": semester_trends,
        "yearwise": yearwise_data,
        "recent_activity": recent_activity,
        "disclaimer": ESTIMATED_DISCLAIMER,
        "insights": {
            "momentum": momentum,
            "best_semester": best_sem,
            "lowest_semester": lowest_sem,
            "degree_progress_pct": degree_progress_pct,
            "recorded_semesters_count": recorded_semesters_count,
        },
    }
