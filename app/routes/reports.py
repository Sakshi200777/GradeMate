"""
Academic Reports and Export Blueprint.
Provides comprehensive summaries, interactive analytics dashboard,
printable PDF-ready transcripts, and full CSV exports.
"""

from datetime import datetime
from decimal import Decimal
import json
from types import SimpleNamespace
from flask import Blueprint, Response, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.semester import Semester
from app.services.analytics_service import (
    calculate_goal_tracker,
    calculate_yearwise_performance,
    compute_semester_comparison,
    generate_analytics_data,
)
from app.services.export_service import (
    generate_comparison_csv,
    generate_csv_report,
    generate_semester_csv,
)
from app.services.gpa_service import calculate_cgpa, calculate_sgpa, extract_semester_marks, to_decimal
from app.services.grading_service import get_grading_scale, get_scale_max

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("/")
@login_required
def index():
    """Renders comprehensive academic performance analytics & reports dashboard."""
    semesters = (
        Semester.query.filter_by(user_id=current_user.id)
        .order_by(Semester.semester_number.asc())
        .all()
    )
    scale_type = getattr(current_user, "grading_scale", "gurugram_10")
    scale_obj = get_grading_scale(scale_type)
    scale_max = float(scale_obj.get("max_points", Decimal("10.00")))

    # Calculate exact analytics and CGPA data
    analytics = generate_analytics_data(semesters, user=current_user)
    cgpa_data = analytics["summary"]

    # Build client-side serialized semester map using centralized marks-based extraction
    semesters_payload = []
    for s in semesters:
        s_obt, s_max, s_pct, s_sgpa = extract_semester_marks(s, scale_name=scale_type)
        semesters_payload.append({
            "id": s.id,
            "number": s.semester_number,
            "term": getattr(s, "academic_term", None) or f"Semester {s.semester_number}",
            "sgpa": float(s_sgpa),
            "marks_obtained": float(s_obt),
            "max_marks": float(s_max),
            "percentage": float(s_pct),
            "passed_count": int(s.passed_count or 0),
            "failed_count": int(s.failed_count or 0),
            "subjects_count": len(s.subjects) if s.subjects else 0,
        })

    return render_template(
        "reports/index.html",
        semesters=semesters,
        cgpa_data=cgpa_data,
        analytics=analytics,
        performance_analysis=analytics.get("performance_analysis", {}),
        weak_subjects=analytics.get("weak_subjects", []),
        grade_improvements=analytics.get("grade_improvements", []),
        backlogs=analytics.get("backlogs", {}),
        goal_tracker=analytics.get("goal_tracker", {}),
        recommendations=analytics.get("recommendations", []),
        semester_trends=analytics.get("semester_trends", {}),
        yearwise=analytics.get("yearwise", {}),
        scale=scale_type,
        scale_max=scale_max,
        scale_title=scale_obj.get("name", "Gurugram University 10-Point Scale"),
        semesters_json=json.dumps(semesters_payload),
    )


@reports_bp.route("/api/goal-calculate")
@login_required
def goal_calculate_api():
    """API endpoint to dynamically simulate required SGPA and marks for a target CGPA."""
    target_val = request.args.get("target_cgpa", type=float)
    up_max = request.args.get("upcoming_max_marks", default=400.0, type=float)

    semesters = (
        Semester.query.filter_by(user_id=current_user.id)
        .order_by(Semester.semester_number.asc())
        .all()
    )
    scale_type = getattr(current_user, "grading_scale", "gurugram_10")
    scale_obj = get_grading_scale(scale_type)
    scale_max = float(scale_obj.get("max_points", Decimal("10.00")))
    cgpa_data = calculate_cgpa(semesters, scale_name=scale_type)

    result = calculate_goal_tracker(
        cgpa_data,
        user=current_user,
        target_cgpa=target_val,
        upcoming_max_marks=up_max,
        scale_max=scale_max,
    )
    return jsonify({"success": True, "goal_tracker": result})


@reports_bp.route("/api/yearwise")
@login_required
def yearwise_api():
    """API endpoint returning exact synchronized Year-wise SGPA and Cumulative CGPA metrics."""
    semesters = (
        Semester.query.filter_by(user_id=current_user.id)
        .order_by(Semester.semester_number.asc())
        .all()
    )
    scale_type = getattr(current_user, "grading_scale", "gurugram_10")
    scale_max = float(get_scale_max(scale_type))
    result = calculate_yearwise_performance(semesters, scale_type=scale_type, scale_max=scale_max)
    return jsonify({"success": True, "yearwise": result})


@reports_bp.route("/api/compare")
@login_required
def compare_api():
    """
    JSON API endpoint returning side-by-side comparative analysis of two chosen semesters.
    Query parameters: sem1 (int/str), sem2 (int/str).
    """
    sem1_id = request.args.get("sem1", type=int)
    sem2_id = request.args.get("sem2", type=int)

    if not sem1_id or not sem2_id:
        return jsonify({"success": False, "error": "Both sem1 and sem2 parameters are required"}), 400

    s1 = Semester.query.filter_by(id=sem1_id, user_id=current_user.id).first()
    s2 = Semester.query.filter_by(id=sem2_id, user_id=current_user.id).first()

    # Fallback to semester_number if ID lookup failed
    if not s1:
        s1 = Semester.query.filter_by(semester_number=sem1_id, user_id=current_user.id).first()
    if not s2:
        s2 = Semester.query.filter_by(semester_number=sem2_id, user_id=current_user.id).first()

    if not s1 or not s2:
        return jsonify({"success": False, "error": "One or both requested semesters not found"}), 404

    comparison = compute_semester_comparison(s1, s2)
    return jsonify({"success": True, "comparison": comparison})


@reports_bp.route("/export-csv")
@login_required
def export_csv():
    """Generates and triggers download of the student's complete academic CSV transcript."""
    semesters = (
        Semester.query.filter_by(user_id=current_user.id)
        .order_by(Semester.semester_number.asc())
        .all()
    )
    csv_content = generate_csv_report(current_user, semesters)

    filename = f"grademate_complete_transcript_{current_user.id}.csv"
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@reports_bp.route("/export-semester/<int:semester_id>")
@login_required
def export_semester_csv(semester_id: int):
    """Generates and triggers download of a specific semester report in CSV format."""
    semester = Semester.query.filter_by(id=semester_id, user_id=current_user.id).first()
    if not semester:
        # Fallback to semester_number
        semester = Semester.query.filter_by(semester_number=semester_id, user_id=current_user.id).first()
    if not semester:
        abort(404, description="Semester record not found")

    csv_content = generate_semester_csv(current_user, semester)
    filename = f"grademate_semester_{semester.semester_number}_report_{current_user.id}.csv"
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@reports_bp.route("/export-comparison")
@login_required
def export_comparison_csv():
    """Generates and triggers download of a side-by-side comparative CSV of two selected semesters."""
    sem1_val = request.args.get("sem1", type=int)
    sem2_val = request.args.get("sem2", type=int)

    if not sem1_val or not sem2_val:
        abort(400, description="sem1 and sem2 query parameters are required")

    s1 = Semester.query.filter_by(id=sem1_val, user_id=current_user.id).first() or \
         Semester.query.filter_by(semester_number=sem1_val, user_id=current_user.id).first()
    s2 = Semester.query.filter_by(id=sem2_val, user_id=current_user.id).first() or \
         Semester.query.filter_by(semester_number=sem2_val, user_id=current_user.id).first()

    if not s1 or not s2:
        abort(404, description="One or both selected semesters could not be found")

    csv_content = generate_comparison_csv(current_user, s1, s2)
    filename = f"grademate_comparison_sem{s1.semester_number}_vs_sem{s2.semester_number}.csv"
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def _format_dob(dob_raw: str | None) -> str | None:
    """Formats YYYY-MM-DD DOB cleanly to 'DD MMM YYYY' while preserving custom strings."""
    if not dob_raw or not str(dob_raw).strip():
        return None
    raw = str(dob_raw).strip()
    try:
        return datetime.strptime(raw, "%Y-%m-%d").strftime("%d %b %Y")
    except ValueError:
        return raw


def _build_semester_marksheet(semester_obj, scale_name: str, scale_max: float) -> dict:
    """Builds exact, marks-based marksheet payload for a single semester."""
    subs = list(getattr(semester_obj, "subjects", None) or [])
    sem_num = int(getattr(semester_obj, "semester_number", 1) or 1)
    term_label = getattr(semester_obj, "academic_term", None) or f"Semester {sem_num}"

    rows = []
    passed_cnt = 0
    failed_cnt = 0

    for idx, sub in enumerate(subs, start=1):
        raw_m = getattr(sub, "marks_obtained", None)
        raw_max = getattr(sub, "max_marks", None)
        if raw_m is not None:
            m_val = float(raw_m)
            max_val = float(raw_max) if raw_max is not None and float(raw_max) > 0 else 100.0
            pct_val = round((m_val / max_val) * 100.0, 2) if max_val > 0 else None
        else:
            m_val = None
            max_val = None
            pct_val = None

        is_pass = bool(getattr(sub, "is_pass", True))
        if not getattr(sub, "is_audit", False):
            if is_pass:
                passed_cnt += 1
            else:
                failed_cnt += 1

        rows.append({
            "s_no": idx,
            "course_code": (getattr(sub, "course_code", None) or "").strip() or "—",
            "course_name": getattr(sub, "course_name", "Subject"),
            "marks_obtained": m_val,
            "max_marks": max_val,
            "percentage": pct_val,
            "grade_letter": getattr(sub, "grade_letter", "—"),
            "is_pass": is_pass,
            "is_audit": bool(getattr(sub, "is_audit", False)),
        })

    sem_obt, sem_max, sem_pct, sem_sgpa = extract_semester_marks(semester_obj, scale_name=scale_name)
    any_marks = sem_max > Decimal("0.00")
    total_marks_obt = float(sem_obt) if any_marks else None
    total_max_m = float(sem_max) if any_marks else None
    actual_pct = float(sem_pct) if any_marks else None

    total_subjects = len([r for r in rows if not r["is_audit"]]) or len(rows)
    sgpa_val = float(sem_sgpa)

    if total_subjects == 0:
        result_status = "NO RECORDS"
    elif failed_cnt > 0 and passed_cnt == 0:
        result_status = "FAIL"
    elif failed_cnt > 0:
        result_status = "REAPPEAR"
    else:
        result_status = "PASS"

    return {
        "semester_id": getattr(semester_obj, "id", None),
        "semester_number": sem_num,
        "academic_term": term_label,
        "subjects": rows,
        "total_subjects": total_subjects,
        "passed_count": passed_cnt,
        "failed_count": failed_cnt,
        "has_marks": any_marks,
        "total_marks_obtained": total_marks_obt,
        "total_max_marks": total_max_m,
        "marks_percentage": actual_pct,
        "has_official_credits": False,
        "is_estimated": False,
        "total_credits": None,
        "total_credit_points": None,
        "sgpa": sgpa_val,
        "sgpa_label": "Marks-Based SGPA = (Obtained / Max Marks) × 10",
        "sgpa_short_label": "Marks-Based SGPA",
        "result_status": result_status,
        "scale_max": scale_max,
    }


@reports_bp.route("/print", methods=["GET", "POST"])
@login_required
def print_transcript():
    """Renders dedicated university-style A4 purple Semester Result Statement / Marksheet."""
    semesters = (
        Semester.query.filter_by(user_id=current_user.id)
        .order_by(Semester.semester_number.asc())
        .all()
    )
    scale_type = getattr(current_user, "grading_scale", "gurugram_10")
    if request.method == "POST":
        scale_type = request.form.get("scale") or scale_type
    scale_obj = get_grading_scale(scale_type)
    scale_max = float(scale_obj.get("max_points", Decimal("10.00")))
    analytics = generate_analytics_data(semesters, user=current_user)
    cgpa_data = analytics["summary"]

    requested_sem = request.args.get("semester", type=int)
    active_semester = None
    is_live_preview = False

    if request.method == "POST":
        # Live unsaved calculator preview support (only uses current form values; never saves fake data)
        req_sem_num = request.form.get("semester_number", type=int) or 1
        calc_mode = request.form.get("calculation_mode", "official_credit")
        names = request.form.getlist("course_name[]")
        codes = request.form.getlist("course_code[]")
        marks_list = request.form.getlist("marks_obtained[]")
        max_list = request.form.getlist("max_marks[]")
        credits_list = request.form.get("credits_json")
        raw_credits_list = json.loads(credits_list) if credits_list else request.form.getlist("credits[]")
        grades_list = request.form.getlist("grade_letter[]")

        payload = []
        for idx, nm in enumerate(names):
            nm_clean = (nm or "").strip() or f"Subject {idx + 1}"
            cd = (codes[idx] if idx < len(codes) else "").strip()
            cr_raw = raw_credits_list[idx] if idx < len(raw_credits_list) else ""
            cr_val = to_decimal(cr_raw) if cr_raw not in (None, "") else Decimal("0.00")
            m_raw = marks_list[idx] if idx < len(marks_list) else ""
            mx_raw = max_list[idx] if idx < len(max_list) else "100"
            m_val = to_decimal(m_raw) if m_raw not in (None, "") else None
            mx_val = to_decimal(mx_raw) if mx_raw not in (None, "") else Decimal("100.00")
            gl = (grades_list[idx] if idx < len(grades_list) else "P").strip().upper()
            payload.append({
                "course_name": nm_clean,
                "course_code": cd,
                "credits": cr_val,
                "marks_obtained": m_val,
                "max_marks": mx_val,
                "grade_letter": gl,
            })

        if payload:
            calc = calculate_sgpa(payload, scale_name=scale_type)
            virtual_subs = [
                SimpleNamespace(
                    course_code=s["course_code"],
                    course_name=s["course_name"],
                    marks_obtained=s["marks_obtained"],
                    max_marks=s["max_marks"],
                    grade_letter=s["grade_letter"],
                    grade_point=Decimal("0.00"),
                    credits=Decimal("0.00"),
                    is_pass=s["is_pass"],
                    is_audit=s["is_audit"],
                )
                for s in calc["subjects"]
            ]
            active_semester = SimpleNamespace(
                id=None,
                semester_number=req_sem_num,
                academic_term=request.form.get("academic_term") or f"Semester {req_sem_num}",
                sgpa=calc["sgpa"],
                total_credits=calc["total_credits"],
                total_grade_points=calc["total_grade_points"],
                subjects=virtual_subs,
            )
            requested_sem = req_sem_num
            is_live_preview = True

    if active_semester is None and semesters:
        if requested_sem:
            active_semester = next((s for s in semesters if s.semester_number == requested_sem), None)
        if active_semester is None:
            active_semester = next((s for s in semesters if s.semester_number == 1), semesters[0])

    sem_report = (
        _build_semester_marksheet(active_semester, scale_type, scale_max)
        if active_semester is not None
        else None
    )

    missing_fields = []
    if not (current_user.father_name and current_user.father_name.strip()):
        missing_fields.append("Father's Name")
    if not (current_user.date_of_birth and current_user.date_of_birth.strip()):
        missing_fields.append("Date of Birth")
    if not (current_user.college_name and current_user.college_name.strip()):
        missing_fields.append("College Name")
    if not (current_user.academic_session and current_user.academic_session.strip()):
        missing_fields.append("Academic Session")
    if not (current_user.student_id and current_user.student_id.strip()):
        missing_fields.append("Roll Number")
    if not (current_user.registration_number and current_user.registration_number.strip()):
        missing_fields.append("Registration Number")

    return render_template(
        "reports/print.html",
        semesters=semesters,
        active_semester=active_semester,
        sem_report=sem_report,
        is_live_preview=is_live_preview,
        cgpa_data=cgpa_data,
        analytics=analytics,
        backlogs=analytics.get("backlogs", {}),
        scale=scale_type,
        scale_max=scale_max,
        scale_title=scale_obj.get("name", "Gurugram University 10-Point Scale"),
        formatted_dob=_format_dob(getattr(current_user, "date_of_birth", None)),
        missing_fields=missing_fields,
        generated_at=datetime.now(),
    )


@reports_bp.route("/print/update-profile", methods=["POST"])
@login_required
def update_print_profile():
    """Updates student identity fields directly from Print Result preview and keeps My Profile synced."""
    sem_num = request.form.get("semester_number", type=int) or 1
    full_name = request.form.get("full_name", "").strip()
    if full_name:
        current_user.full_name = full_name
    current_user.father_name = request.form.get("father_name", "").strip() or None
    current_user.mother_name = request.form.get("mother_name", "").strip() or None
    current_user.date_of_birth = request.form.get("date_of_birth", "").strip() or None
    current_user.college_name = request.form.get("college_name", "").strip() or None
    univ = request.form.get("university_name", "").strip()
    if univ:
        current_user.university_name = univ
    course = request.form.get("course", "").strip()
    if course:
        current_user.course = course
    branch = request.form.get("branch", "").strip()
    if branch:
        current_user.branch = branch
    current_user.academic_session = request.form.get("academic_session", "").strip() or None
    current_user.student_id = request.form.get("student_id", "").strip() or None
    current_user.registration_number = request.form.get("registration_number", "").strip() or None
    current_user.exam_type = request.form.get("exam_type", "").strip() or None

    db.session.commit()
    flash("Student information saved to My Profile and synced to your marksheet.", "success")
    return redirect(url_for("reports.print_transcript", semester=sem_num))
