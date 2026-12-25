"""
Semesters Management Blueprint.
Provides CRUD operations for academic semesters and course subjects with strict user isolation.
"""

from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.semester import Semester
from app.models.subject import Subject
from app.services.gpa_service import (
    calculate_custom_yearwise_cgpa,
    calculate_sgpa,
    calculate_yearwise_cgpa_summary,
    sync_semester_subjects,
)
from app.services.grading_service import AVAILABLE_SCALES, get_grade_options, get_grade_point

semesters_bp = Blueprint("semesters", __name__, url_prefix="/semesters")


@semesters_bp.route("/")
@login_required
def index():
    """Lists all semesters belonging to the authenticated student alongside Year-Wise CGPA Calculator."""
    semesters = (
        Semester.query.filter_by(user_id=current_user.id)
        .order_by(Semester.semester_number.asc())
        .all()
    )
    scale = getattr(current_user, "grading_scale", "gurugram_10")
    yearwise_summary = calculate_yearwise_cgpa_summary(semesters, scale_name=scale)
    default_year = yearwise_summary.get("default_selected_year", 1)
    default_pair = [2 * default_year - 1, 2 * default_year]
    initial_custom_yearwise = calculate_custom_yearwise_cgpa(
        semesters, default_pair, scale_name=scale
    )
    return render_template(
        "semesters/index.html",
        semesters=semesters,
        scale=scale,
        scales=AVAILABLE_SCALES,
        yearwise_summary=yearwise_summary,
        initial_custom_yearwise=initial_custom_yearwise,
    )


@semesters_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_semester():
    """Renders semester creation form and persists new semester with its subjects."""
    scale = getattr(current_user, "grading_scale", "gurugram_10")
    grade_options = get_grade_options(scale)

    if request.method == "POST":
        sem_num_str = request.form.get("semester_number", "").strip()
        academic_term = request.form.get("academic_term", "").strip()

        try:
            sem_num = int(sem_num_str)
            if sem_num < 1:
                raise ValueError
        except ValueError:
            flash("Please enter a valid positive semester number.", "danger")
            return render_template(
                "semesters/form.html",
                action="new",
                grade_options=grade_options,
                scale=scale,
            )

        # Check for duplicate semester number
        existing = Semester.query.filter_by(
            user_id=current_user.id, semester_number=sem_num
        ).first()
        if existing:
            flash(
                f"Semester {sem_num} already exists. You can edit it instead.",
                "warning",
            )
            return redirect(url_for("semesters.edit_semester", semester_id=existing.id))

        # Parse subjects from tabular form inputs (credits ignored; marks-based only)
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
                continue  # skip blank rows
            code = codes[i].strip() if i < len(codes) else ""
            sub_type = subject_types[i].strip() if i < len(subject_types) and subject_types[i].strip() else "Theory"

            raw_m = marks_obt_list[i].strip() if i < len(marks_obt_list) else ""
            raw_mx = max_marks_list[i].strip() if i < len(max_marks_list) else "100"
            marks_obt = Decimal(str(raw_m)) if raw_m != "" else None
            max_m = Decimal(str(raw_mx)) if raw_mx != "" else Decimal("100.00")

            grade_letter = grades[i].strip().upper() if i < len(grades) and grades[i].strip() else "P"
            is_audit = (sub_type.lower() == "audit")

            subjects_payload.append({
                "course_code": code,
                "course_name": name,
                "credits": Decimal("0.00"),
                "marks_obtained": marks_obt,
                "max_marks": max_m,
                "grade_letter": grade_letter,
                "grade_point": Decimal("0.00"),
                "subject_type": sub_type,
                "is_audit": is_audit,
            })

        if not subjects_payload:
            flash("Please add at least one subject with marks.", "danger")
            return render_template(
                "semesters/form.html",
                action="new",
                grade_options=grade_options,
                scale=scale,
            )

        # Calculate marks-based SGPA and marks metrics
        calc = calculate_sgpa(subjects_payload, scale_name=scale)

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
        db.session.flush()  # allocate ID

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
        flash(f"Semester {sem_num} saved successfully with SGPA: {calc['sgpa']:.2f}!", "success")
        return redirect(url_for("semesters.view_semester", semester_id=semester.id))

    # Next default semester number
    existing_count = Semester.query.filter_by(user_id=current_user.id).count()
    suggested_num = existing_count + 1

    return render_template(
        "semesters/form.html",
        action="new",
        suggested_num=suggested_num,
        grade_options=grade_options,
        scale=scale,
        semester=None,
    )


@semesters_bp.route("/<int:semester_id>")
@login_required
def view_semester(semester_id: int):
    """Displays comprehensive breakdown of a single semester and its courses."""
    semester = Semester.query.filter_by(id=semester_id, user_id=current_user.id).first_or_404()
    scale = getattr(current_user, "grading_scale", "gurugram_10")
    return render_template("semesters/detail.html", semester=semester, scale=scale)


@semesters_bp.route("/<int:semester_id>/edit", methods=["GET", "POST"])
@login_required
def edit_semester(semester_id: int):
    """Edits an existing semester and synchronizes its subjects."""
    semester = Semester.query.filter_by(id=semester_id, user_id=current_user.id).first_or_404()
    scale = getattr(current_user, "grading_scale", "gurugram_10")
    grade_options = get_grade_options(scale)

    if request.method == "POST":
        sem_num_str = request.form.get("semester_number", "").strip()
        academic_term = request.form.get("academic_term", "").strip()

        try:
            sem_num = int(sem_num_str)
            if sem_num < 1:
                raise ValueError
        except ValueError:
            flash("Please enter a valid positive semester number.", "danger")
            return render_template(
                "semesters/form.html",
                action="edit",
                semester=semester,
                grade_options=grade_options,
                scale=scale,
            )

        # Ensure no conflict with another semester
        conflict = Semester.query.filter(
            Semester.user_id == current_user.id,
            Semester.semester_number == sem_num,
            Semester.id != semester.id,
        ).first()
        if conflict:
            flash(f"Semester {sem_num} already exists elsewhere.", "warning")
            return render_template(
                "semesters/form.html",
                action="edit",
                semester=semester,
                grade_options=grade_options,
                scale=scale,
            )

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

            raw_m = marks_obt_list[i].strip() if i < len(marks_obt_list) else ""
            raw_mx = max_marks_list[i].strip() if i < len(max_marks_list) else "100"
            marks_obt = Decimal(str(raw_m)) if raw_m != "" else None
            max_m = Decimal(str(raw_mx)) if raw_mx != "" else Decimal("100.00")

            grade_letter = grades[i].strip().upper() if i < len(grades) and grades[i].strip() else "P"
            is_audit = (sub_type.lower() == "audit")

            subjects_payload.append({
                "course_code": code,
                "course_name": name,
                "credits": Decimal("0.00"),
                "marks_obtained": marks_obt,
                "max_marks": max_m,
                "grade_letter": grade_letter,
                "grade_point": Decimal("0.00"),
                "subject_type": sub_type,
                "is_audit": is_audit,
            })

        if not subjects_payload:
            flash("Please keep at least one subject with marks.", "danger")
            return render_template(
                "semesters/form.html",
                action="edit",
                semester=semester,
                grade_options=grade_options,
                scale=scale,
            )

        calc = calculate_sgpa(subjects_payload, scale_name=scale)

        semester.semester_number = sem_num
        semester.academic_term = academic_term or f"Semester {sem_num}"
        semester.sgpa = calc["sgpa"]
        semester.total_credits = calc["total_credits"]
        semester.total_grade_points = calc["total_grade_points"]
        semester.total_marks_obtained = calc["total_marks_obtained"]
        semester.total_max_marks = calc["total_max_marks"]
        semester.marks_percentage = calc["marks_percentage"]
        semester.passed_count = calc["passed_count"]
        semester.failed_count = calc["failed_count"]

        # Synchronize subjects in place using (semester_id, course_code) matching
        sync_semester_subjects(semester, calc["subjects"], current_user.id)

        db.session.commit()
        flash(f"Semester {sem_num} updated successfully! New SGPA: {calc['sgpa']:.2f}", "success")
        return redirect(url_for("semesters.view_semester", semester_id=semester.id))

    return render_template(
        "semesters/form.html",
        action="edit",
        semester=semester,
        grade_options=grade_options,
        scale=scale,
    )


@semesters_bp.route("/<int:semester_id>/delete", methods=["POST"])
@login_required
def delete_semester(semester_id: int):
    """Deletes a semester and all associated subjects."""
    semester = Semester.query.filter_by(id=semester_id, user_id=current_user.id).first_or_404()
    sem_num = semester.semester_number
    db.session.delete(semester)
    db.session.commit()
    flash(f"Semester {sem_num} has been permanently deleted.", "info")
    return redirect(url_for("dashboard.index"))


@semesters_bp.route("/load-sample-data", methods=["POST"])
@login_required
def load_sample_data():
    """Populates realistic multi-semester academic records for instant visualization."""
    scale = getattr(current_user, "grading_scale", "gurugram_10")
    
    # If user already has semesters, don't overwrite unless they want to
    existing = Semester.query.filter_by(user_id=current_user.id).first()
    if existing:
        flash("You already have semester records. Delete or edit existing ones to add more.", "warning")
        return redirect(url_for("dashboard.index"))

    sample_semesters = [
        {
            "num": 1,
            "term": "Semester 1 (Autumn 2023)",
            "courses": [
                ("CS101", "Introduction to Computing", Decimal("4.0"), "O" if scale != "us_4" else "A", Decimal("92.0"), Decimal("100.0")),
                ("MATH101", "Calculus & Analytical Geometry", Decimal("4.0"), "A+" if scale != "us_4" else "A", Decimal("85.0"), Decimal("100.0")),
                ("PHY101", "Applied Physics & Optics", Decimal("4.0"), "A" if scale != "us_4" else "B+", Decimal("74.0"), Decimal("100.0")),
                ("ENG101", "Technical Communication", Decimal("3.0"), "A+" if scale != "us_4" else "A", Decimal("84.0"), Decimal("100.0")),
                ("CS102", "Python Programming Lab", Decimal("2.0"), "O" if scale != "us_4" else "A", Decimal("95.0"), Decimal("100.0")),
            ],
        },
        {
            "num": 2,
            "term": "Semester 2 (Spring 2024)",
            "courses": [
                ("CS201", "Data Structures & Algorithms", Decimal("4.0"), "O" if scale != "us_4" else "A", Decimal("94.0"), Decimal("100.0")),
                ("MATH201", "Linear Algebra & Probability", Decimal("4.0"), "A+" if scale != "us_4" else "A-", Decimal("86.0"), Decimal("100.0")),
                ("EE201", "Digital Electronics & Logic", Decimal("3.0"), "A" if scale != "us_4" else "B+", Decimal("72.0"), Decimal("100.0")),
                ("CS202", "Object-Oriented Programming (Java)", Decimal("4.0"), "A+" if scale != "us_4" else "A", Decimal("88.0"), Decimal("100.0")),
                ("EVS101", "Environmental Science & Sustainability", Decimal("2.0"), "O" if scale != "us_4" else "A", Decimal("91.0"), Decimal("100.0")),
            ],
        },
        {
            "num": 3,
            "term": "Semester 3 (Autumn 2024)",
            "courses": [
                ("CS301", "Database Management Systems", Decimal("4.0"), "O" if scale != "us_4" else "A", Decimal("93.0"), Decimal("100.0")),
                ("CS302", "Computer Networks & Protocols", Decimal("4.0"), "A+" if scale != "us_4" else "A", Decimal("82.0"), Decimal("100.0")),
                ("CS303", "Operating Systems Internals", Decimal("4.0"), "O" if scale != "us_4" else "A", Decimal("90.0"), Decimal("100.0")),
                ("CS304", "Full-Stack Web Development", Decimal("3.0"), "O" if scale != "us_4" else "A", Decimal("95.0"), Decimal("100.0")),
                ("MATH301", "Discrete Mathematical Structures", Decimal("4.0"), "A" if scale != "us_4" else "B+", Decimal("76.0"), Decimal("100.0")),
            ],
        },
    ]

    for s_data in sample_semesters:
        payload = []
        for code, name, _credits, grade, m_obt, m_max in s_data["courses"]:
            payload.append({
                "course_code": code,
                "course_name": name,
                "credits": Decimal("0.00"),
                "marks_obtained": m_obt,
                "max_marks": m_max,
                "grade_letter": grade,
                "grade_point": Decimal("0.00"),
                "is_audit": False,
            })
        calc = calculate_sgpa(payload, scale_name=scale)
        sem = Semester(
            user_id=current_user.id,
            semester_number=s_data["num"],
            academic_term=s_data["term"],
            sgpa=calc["sgpa"],
            total_credits=calc["total_credits"],
            total_grade_points=calc["total_grade_points"],
            total_marks_obtained=calc["total_marks_obtained"],
            total_max_marks=calc["total_max_marks"],
            marks_percentage=calc["marks_percentage"],
            passed_count=calc["passed_count"],
            failed_count=calc["failed_count"],
        )
        db.session.add(sem)
        db.session.flush()

        for p in calc["subjects"]:
            sub = Subject(
                semester_id=sem.id,
                user_id=current_user.id,
                course_code=p["course_code"],
                course_name=p["course_name"],
                credits=p["credits"],
                marks_obtained=p["marks_obtained"],
                max_marks=p["max_marks"],
                grade_letter=p["grade_letter"],
                grade_point=p["grade_point"],
                subject_type=p.get("subject_type", "Theory"),
                is_pass=p["is_pass"],
                is_audit=p["is_audit"],
            )
            db.session.add(sub)

    db.session.commit()
    flash("Sample academic record loaded successfully! Explore your charts, trends, and analytics below.", "success")
    return redirect(url_for("dashboard.index"))


@semesters_bp.route("/clear-all", methods=["POST"])
@login_required
def clear_all_semesters():
    """Resets all semester records for the authenticated user."""
    Semester.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    flash("All semester records have been cleared.", "info")
    return redirect(url_for("dashboard.index"))


