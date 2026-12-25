"""
GPA & Marks Calculator Blueprint.
Provides an interactive real-time Marks-to-Performance, SGPA, CGPA, and Percentage calculator.
Supports official Gurugram University CBCS ordinance with dynamic grade determination.
"""

from decimal import Decimal, ROUND_HALF_UP

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.semester import Semester
from app.models.subject import Subject
from app.services.gpa_service import (
    TWO_PLACES,
    calculate_cgpa,
    calculate_custom_yearwise_cgpa,
    calculate_sgpa,
    calculate_yearwise_cgpa_summary,
    extract_semester_marks,
    sync_semester_subjects,
    to_decimal,
)
from app.services.grading_service import (
    AVAILABLE_SCALES,
    calculate_grade_from_marks,
    convert_cgpa_to_percentage,
    get_grade_options,
    get_grade_point,
    get_grading_scale,
)

calculator_bp = Blueprint("calculator", __name__, url_prefix="/calculator")


@calculator_bp.route("/")
def index():
    """Renders interactive standalone Marks & GPA calculator with live recalculation and semester sync."""
    scale = (
        getattr(current_user, "grading_scale", "gurugram_10")
        if current_user.is_authenticated
        else "gurugram_10"
    )
    grade_options = get_grade_options(scale)
    scale_info = get_grading_scale(scale)

    existing_semesters = []
    existing_stats = None
    suggested_num = 1
    selected_sem_num = 1
    loaded_semester = None
    loaded_subjects = []

    if current_user.is_authenticated:
        existing_semesters = (
            Semester.query.filter_by(user_id=current_user.id)
            .order_by(Semester.semester_number.asc())
            .all()
        )
        existing_stats = calculate_cgpa(existing_semesters, scale_name=scale)
        suggested_num = len(existing_semesters) + 1

        sem_param = request.args.get("sem", type=int)
        if sem_param and 1 <= sem_param <= 16:
            selected_sem_num = sem_param
        elif existing_semesters:
            selected_sem_num = existing_semesters[0].semester_number
        else:
            selected_sem_num = 1

        loaded_semester = next(
            (s for s in existing_semesters if s.semester_number == selected_sem_num), None
        )
        if loaded_semester:
            loaded_subjects = loaded_semester.subjects

    existing_sem_data = []
    for s in existing_semesters:
        s_obt, s_max, s_pct, s_sgpa = extract_semester_marks(s, scale_name=scale)
        existing_sem_data.append({
            "semester_number": s.semester_number,
            "marks_obtained": float(s_obt),
            "max_marks": float(s_max),
            "marks_percentage": float(s_pct),
            "sgpa": float(s_sgpa),
            "calculation_mode": "marks_based",
        })
    initial_calc_mode = "marks_based"
    yearwise_summary = calculate_yearwise_cgpa_summary(existing_semesters, scale_name=scale)
    default_year = yearwise_summary.get("default_selected_year", 1)
    default_pair = [2 * default_year - 1, 2 * default_year]
    initial_custom_yearwise = calculate_custom_yearwise_cgpa(
        existing_semesters, default_pair, scale_name=scale
    )
    initial_mode = request.args.get("mode", "semester").strip().lower()
    if initial_mode not in ("semester", "yearwise"):
        initial_mode = "semester"

    return render_template(
        "calculator/index.html",
        scale=scale,
        scale_info=scale_info,
        scales=AVAILABLE_SCALES,
        grade_options=grade_options,
        existing_stats=existing_stats,
        existing_semesters=existing_semesters,
        existing_sem_data=existing_sem_data,
        initial_calc_mode=initial_calc_mode,
        yearwise_summary=yearwise_summary,
        initial_custom_yearwise=initial_custom_yearwise,
        initial_mode=initial_mode,
        suggested_num=suggested_num,
        selected_sem_num=selected_sem_num,
        loaded_semester=loaded_semester,
        loaded_subjects=loaded_subjects,
    )


@calculator_bp.route("/api/yearwise", methods=["GET", "POST"])
def get_yearwise_cgpa():
    """
    Returns live marks-based Year-Wise CGPA metrics calculated directly
    from the authenticated student's saved Semester Records.
    Supports both GET summary and POST custom semester selection (e.g. {"semesters": [1, 2]}).
    """
    payload = request.get_json(silent=True) or {}
    scale = (
        payload.get("scale")
        or request.args.get("scale")
        or (
            getattr(current_user, "grading_scale", "gurugram_10")
            if current_user.is_authenticated
            else "gurugram_10"
        )
    )
    if scale not in AVAILABLE_SCALES:
        scale = "gurugram_10"

    # Parse selected semesters if provided
    selected_sems = payload.get("semesters")
    if selected_sems is None and request.args.get("semesters"):
        selected_sems = [
            int(x.strip())
            for x in request.args.get("semesters", "").split(",")
            if x.strip().isdigit()
        ]
    custom_label = payload.get("year_label") or request.args.get("year_label")

    if not current_user.is_authenticated:
        summary = calculate_yearwise_cgpa_summary([], scale_name=scale)
        custom_res = calculate_custom_yearwise_cgpa(
            [], selected_sems if selected_sems is not None else [1, 2], custom_label=custom_label, scale_name=scale
        )
        return jsonify({
            "success": True,
            "authenticated": False,
            "yearwise": summary,
            "custom_result": custom_res,
        })

    existing_semesters = (
        Semester.query.filter_by(user_id=current_user.id)
        .order_by(Semester.semester_number.asc())
        .all()
    )
    summary = calculate_yearwise_cgpa_summary(existing_semesters, scale_name=scale)

    if selected_sems is None:
        dy = summary.get("default_selected_year", 1)
        selected_sems = [2 * dy - 1, 2 * dy]

    custom_res = calculate_custom_yearwise_cgpa(
        existing_semesters, selected_sems, custom_label=custom_label, scale_name=scale
    )
    return jsonify({
        "success": True,
        "authenticated": True,
        "yearwise": summary,
        "custom_result": custom_res,
    })


@calculator_bp.route("/api/semester/<int:sem_num>")
def get_semester_data(sem_num: int):
    """Returns saved subjects and metrics for a semester to support seamless two-way switching."""
    if not current_user.is_authenticated:
        return jsonify({
            "exists": False,
            "semester_number": sem_num,
            "academic_term": f"Semester {sem_num}",
            "sgpa": 0.0,
            "total_credits": 0.0,
            "subjects": [],
        })

    semester = Semester.query.filter_by(
        user_id=current_user.id, semester_number=sem_num
    ).first()

    if not semester:
        return jsonify({
            "exists": False,
            "semester_number": sem_num,
            "academic_term": f"Semester {sem_num}",
            "sgpa": 0.0,
            "total_credits": 0.0,
            "subjects": [],
        })

    scale = getattr(current_user, "grading_scale", "gurugram_10")
    s_obt, s_max, s_pct, s_sgpa = extract_semester_marks(semester, scale_name=scale)
    return jsonify({
        "exists": True,
        "semester_id": semester.id,
        "semester_number": semester.semester_number,
        "academic_term": semester.academic_term,
        "sgpa": float(s_sgpa),
        "total_credits": 0.0,
        "total_grade_points": 0.0,
        "total_marks_obtained": float(s_obt),
        "total_max_marks": float(s_max),
        "marks_percentage": float(s_pct),
        "passed_count": semester.passed_count,
        "failed_count": semester.failed_count,
        "calculation_mode": "marks_based",
        "subjects": [s.to_dict() for s in semester.subjects],
    })


@calculator_bp.route("/api/calculate", methods=["POST"])
def calculate():
    """API endpoint to validate marks and calculate marks-based SGPA, CGPA, and percentage."""
    data = request.get_json(silent=True) or {}
    scale = data.get("scale", "gurugram_10")
    courses = data.get("courses", [])

    subjects_payload = []
    errors = []

    for idx, c in enumerate(courses, start=1):
        name = str(c.get("name", "")).strip() or f"Subject {idx}"
        code = str(c.get("code", "")).strip()

        # Marks validation (credits & grade points have zero role in calculation)
        raw_marks = c.get("marks_obtained")
        raw_max = c.get("max_marks", 100.0)

        marks_obtained = None
        max_marks = Decimal("100.00")

        if raw_marks is not None and str(raw_marks).strip() != "":
            try:
                marks_obtained = to_decimal(raw_marks)
                max_marks = to_decimal(raw_max) if raw_max not in (None, "") else Decimal("100.00")

                if max_marks <= Decimal("0.00"):
                    errors.append(f"Subject {idx} ({name}): Maximum marks must be greater than zero.")
                    max_marks = Decimal("100.00")

                if marks_obtained < Decimal("0.00"):
                    errors.append(f"Subject {idx} ({name}): Marks obtained cannot be negative.")
                    marks_obtained = Decimal("0.00")
                elif marks_obtained > max_marks:
                    errors.append(
                        f"Subject {idx} ({name}): Marks obtained ({marks_obtained}) cannot exceed maximum marks ({max_marks})."
                    )
                    marks_obtained = max_marks
            except Exception:
                marks_obtained = None

        grade_letter = str(c.get("grade", "P")).strip().upper()
        is_audit = bool(c.get("is_audit", False))

        subjects_payload.append({
            "course_name": name,
            "course_code": code,
            "credits": Decimal("0.00"),
            "marks_obtained": marks_obtained,
            "max_marks": max_marks,
            "grade_letter": grade_letter,
            "is_audit": is_audit,
        })

    result = calculate_sgpa(subjects_payload, scale_name=scale)

    # Compute provisional combined CGPA using combined marks across all included semesters
    scale_obj = get_grading_scale(scale)
    scale_max_dec = to_decimal(scale_obj.get("max_points", Decimal("10.00")))
    if scale_max_dec <= Decimal("0.00"):
        scale_max_dec = Decimal("10.00")

    cgpa_calculation_method = "marks_based"
    cgpa_method_label = "Marks-Based CGPA"
    cgpa_is_estimated = False

    if current_user.is_authenticated:
        existing = (
            Semester.query.filter_by(user_id=current_user.id)
            .order_by(Semester.semester_number.asc())
            .all()
        )
        req_sem_num = data.get("semester_number")
        other_semesters = [s for s in existing if s.semester_number != req_sem_num] if req_sem_num else existing
        other_stats = calculate_cgpa(other_semesters, scale_name=scale)
        comb_obt = other_stats["cumulative_marks_obtained"] + result["total_marks_obtained"]
        comb_max = other_stats["cumulative_max_marks"] + result["total_max_marks"]
        if comb_max > Decimal("0.00"):
            provisional_cgpa_dec = ((comb_obt / comb_max) * scale_max_dec).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        else:
            provisional_cgpa_dec = Decimal("0.00")
    else:
        provisional_cgpa_dec = result["sgpa"]
    provisional_cgpa = float(provisional_cgpa_dec)
    cgpa_converted_pct = None

    # Prepare JSON response
    response_courses = []
    for s in result["subjects"]:
        response_courses.append({
            "course_code": s["course_code"],
            "course_name": s["course_name"],
            "credits": 0.0,
            "marks_obtained": float(s["marks_obtained"]) if s["marks_obtained"] is not None else None,
            "max_marks": float(s["max_marks"]) if s["max_marks"] is not None else 100.0,
            "marks_percentage": float(s["marks_percentage"]) if s["marks_percentage"] is not None else None,
            "grade_letter": s["grade_letter"],
            "grade_point": 0.0,
            "earned_points": 0.0,
            "credit_points": 0.0,
            "is_pass": s["is_pass"],
            "status": s["status"],
        })

    return jsonify({
        "success": True,
        "errors": errors,
        "sgpa": float(result["sgpa"]),
        "calculation_mode": result["calculation_mode"],
        "effective_mode": result["effective_mode"],
        "is_estimated": result["is_estimated"],
        "sgpa_label": result["sgpa_label"],
        "has_missing_credits": result["has_missing_credits"],
        "missing_credit_subjects": result["missing_credit_subjects"],
        "non_audit_count": result["non_audit_count"],
        "total_subject_grade_points": float(result["total_subject_grade_points"]),
        "total_credits": float(result["total_credits"]),
        "total_grade_points": float(result["total_grade_points"]),
        "total_marks_obtained": float(result["total_marks_obtained"]),
        "total_max_marks": float(result["total_max_marks"]),
        "marks_percentage": float(result["marks_percentage"]),
        "conversion_verified": result["conversion_verified"],
        "official_converted_percentage": (
            float(result["official_converted_percentage"])
            if result["official_converted_percentage"] is not None
            else None
        ),
        "sgpa_converted_percentage": (
            float(result["official_converted_percentage"])
            if result["official_converted_percentage"] is not None
            else None
        ),
        "cgpa_converted_percentage": (
            float(cgpa_converted_pct)
            if cgpa_converted_pct is not None
            else None
        ),
        "cgpa_calculation_method": cgpa_calculation_method,
        "cgpa_method_label": cgpa_method_label,
        "cgpa_is_estimated": cgpa_is_estimated,
        "conversion_display": result["conversion_display"],
        "conversion_formula_label": result["conversion_formula_label"],
        "provisional_cgpa": provisional_cgpa,
        "has_marks": result["has_marks"],
        "passed_count": result["passed_count"],
        "failed_count": result["failed_count"],
        "overall_grade": result["overall_grade"],
        "overall_status": result["overall_status"],
        "scale": scale,
        "courses_count": len(response_courses),
        "courses": response_courses,
    })


@calculator_bp.route("/save", methods=["POST"])
@login_required
def save_semester():
    """Persists calculated marks and semester directly into student academic records."""
    scale = request.form.get("scale", "").strip() or getattr(current_user, "grading_scale", "gurugram_10")
    calculation_mode = request.form.get("calculation_mode", "official_credit").strip()
    sem_num_str = request.form.get("semester_number", "").strip()
    academic_term = request.form.get("academic_term", "").strip()

    try:
        sem_num = int(sem_num_str)
        if sem_num < 1:
            raise ValueError
    except ValueError:
        flash("Please provide a valid semester number (e.g. 1, 2, 3).", "danger")
        return redirect(url_for("calculator.index"))

    # Parse subjects from tabular inputs (credits ignored; marks-based only)
    codes = request.form.getlist("course_code[]")
    names = request.form.getlist("course_name[]")
    marks_obt_list = request.form.getlist("marks_obtained[]")
    max_marks_list = request.form.getlist("max_marks[]")
    grades = request.form.getlist("grade_letter[]")
    subject_types = request.form.getlist("subject_type[]")

    subjects_payload = []
    for i in range(len(names)):
        name = names[i].strip() if i < len(names) else ""
        if not name:
            continue
        code = codes[i].strip() if i < len(codes) else ""
        sub_type = subject_types[i].strip() if i < len(subject_types) and subject_types[i].strip() else "Theory"

        raw_marks = marks_obt_list[i].strip() if i < len(marks_obt_list) else ""
        raw_max = max_marks_list[i].strip() if i < len(max_marks_list) else "100"
        marks_obt = to_decimal(raw_marks) if raw_marks != "" else None
        max_m = to_decimal(raw_max) if raw_max != "" else Decimal("100.00")

        grade_letter = grades[i].strip().upper() if i < len(grades) and grades[i].strip() else "P"
        is_audit = (sub_type.lower() == "audit")

        subjects_payload.append({
            "course_code": code,
            "course_name": name,
            "credits": Decimal("0.00"),
            "marks_obtained": marks_obt,
            "max_marks": max_m,
            "grade_letter": grade_letter,
            "subject_type": sub_type,
            "is_audit": is_audit,
        })

    if not subjects_payload:
        flash("Please enter at least one subject with marks or grade.", "danger")
        return redirect(url_for("calculator.index", sem=sem_num))

    calc = calculate_sgpa(subjects_payload, scale_name=scale, calculation_mode=calculation_mode)

    matching_semesters = (
        Semester.query.filter_by(user_id=current_user.id, semester_number=sem_num)
        .order_by(Semester.id.asc())
        .all()
    )
    existing = matching_semesters[0] if matching_semesters else None

    if existing:
        # Remove any stray duplicate Semester rows for this semester_number
        for dup_sem in matching_semesters[1:]:
            db.session.delete(dup_sem)

        # Synchronize and update existing semester record
        existing.academic_term = academic_term or existing.academic_term or f"Semester {sem_num}"
        existing.sgpa = calc["sgpa"]
        existing.total_credits = calc["total_credits"]
        existing.total_grade_points = calc["total_grade_points"]
        existing.total_marks_obtained = calc["total_marks_obtained"]
        existing.total_max_marks = calc["total_max_marks"]
        existing.marks_percentage = calc["marks_percentage"]
        existing.passed_count = calc["passed_count"]
        existing.failed_count = calc["failed_count"]

        # Synchronize subjects in place using (semester_id, course_code) matching
        sync_semester_subjects(existing, calc["subjects"], current_user.id)

        db.session.commit()
        sgpa_desc = calc.get("sgpa_label", "SGPA")
        flash(
            f"Semester {sem_num} saved successfully! {sgpa_desc}: {calc['sgpa']:.2f} | Percentage: {calc['marks_percentage']:.2f}% (Records updated & synchronized)",
            "success",
        )
        return redirect(url_for("semesters.view_semester", semester_id=existing.id))

    # Otherwise create brand new semester record
    semester = Semester(
        user_id=current_user.id,
        semester_number=sem_num,
        academic_term=academic_term or f"Semester {sem_num}",
        sgpa=calc["sgpa"],
        total_credits=calc["total_credits"],
        total_grade_points=calc["total_grade_points"],
        total_marks_obtained=calc["total_marks_obtained"],
        total_max_marks=calc["total_max_marks"],
        marks_percentage=calc["marks_percentage"],
        passed_count=calc["passed_count"],
        failed_count=calc["failed_count"],
    )
    db.session.add(semester)
    db.session.flush()

    for sub_data in calc["subjects"]:
        subj = Subject(
            semester_id=semester.id,
            user_id=current_user.id,
            course_code=sub_data["course_code"],
            course_name=sub_data["course_name"],
            credits=sub_data["credits"],
            marks_obtained=sub_data["marks_obtained"],
            max_marks=sub_data["max_marks"],
            grade_letter=sub_data["grade_letter"],
            grade_point=sub_data["grade_point"],
            subject_type=sub_data.get("subject_type", "Theory"),
            is_pass=sub_data["is_pass"],
            is_audit=sub_data["is_audit"],
        )
        db.session.add(subj)

    db.session.commit()
    flash(
        f"Semester {sem_num} saved successfully! SGPA: {calc['sgpa']:.2f} | Percentage: {calc['marks_percentage']:.2f}%",
        "success",
    )
    return redirect(url_for("semesters.view_semester", semester_id=semester.id))
