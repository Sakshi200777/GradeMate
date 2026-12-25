"""
What-If Academic Planner Blueprint.
Determines required upcoming semester SGPA to achieve target CGPA milestones.
Computes mathematical feasibility boundaries according to active university ordinance (Gurugram 10.0 scale).
"""

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.planner import PlannerTarget
from app.models.semester import Semester
from app.services.gpa_service import calculate_cgpa, to_decimal
from app.services.grading_service import get_grading_scale, get_scale_max
from app.services.planner_service import calculate_required_sgpa

planner_bp = Blueprint("planner", __name__, url_prefix="/planner")


def _parse_finite_decimal(raw_value, field_label):
    """Parse a finite Decimal from form/JSON input without crashing."""
    if raw_value is None or str(raw_value).strip() == "":
        raise ValueError(f"{field_label} is required.")
    try:
        parsed = Decimal(str(raw_value).strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{field_label} must be a valid number.") from exc
    if not parsed.is_finite():
        raise ValueError(f"{field_label} must be a finite number.")
    return parsed


def _parse_planner_inputs(raw_data, scale_max):
    """Validate and normalize the four planner projection inputs."""
    try:
        current_marks_obtained = _parse_finite_decimal(
            raw_data.get("current_marks_obtained"),
            "Current Total Marks Obtained",
        )
        current_max_marks = _parse_finite_decimal(
            raw_data.get("current_max_marks"),
            "Current Maximum Total Marks",
        )
        target_cgpa = _parse_finite_decimal(
            raw_data.get("target_cgpa"),
            "Target Cumulative CGPA",
        )
        upcoming_max_marks = _parse_finite_decimal(
            raw_data.get("upcoming_max_marks"),
            "Upcoming Semester Maximum Marks",
        )
    except ValueError as err:
        return None, str(err)

    if current_marks_obtained < Decimal("0.00") or current_marks_obtained > Decimal("50000.00"):
        return None, "Current Total Marks Obtained must be between 0 and 50000."
    if current_max_marks < Decimal("0.00") or current_max_marks > Decimal("50000.00"):
        return None, "Current Maximum Total Marks must be between 0 and 50000."
    if target_cgpa < Decimal("0.00") or target_cgpa > scale_max:
        return None, f"Target Cumulative CGPA must be between 0 and {scale_max:.2f}."
    if upcoming_max_marks <= Decimal("0.00") or upcoming_max_marks > Decimal("50000.00"):
        return None, "Upcoming Semester Maximum Marks must be greater than 0 and at most 50000."

    return {
        "current_marks_obtained": current_marks_obtained.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "current_max_marks": current_max_marks.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "target_cgpa": target_cgpa.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "upcoming_max_marks": upcoming_max_marks.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
    }, None


def _upsert_user_target(user, parsed_values):
    """Create or update the authenticated user's single persistent PlannerTarget row."""
    now_utc = datetime.now(UTC)
    target_rec = PlannerTarget.query.filter_by(user_id=user.id).first()
    if target_rec is None:
        target_rec = PlannerTarget(
            user_id=user.id,
            current_marks_obtained=parsed_values["current_marks_obtained"],
            current_max_marks=parsed_values["current_max_marks"],
            target_cgpa=parsed_values["target_cgpa"],
            upcoming_max_marks=parsed_values["upcoming_max_marks"],
            created_at=now_utc,
            updated_at=now_utc,
        )
        db.session.add(target_rec)
    else:
        target_rec.current_marks_obtained = parsed_values["current_marks_obtained"]
        target_rec.current_max_marks = parsed_values["current_max_marks"]
        target_rec.target_cgpa = parsed_values["target_cgpa"]
        target_rec.upcoming_max_marks = parsed_values["upcoming_max_marks"]
        target_rec.updated_at = now_utc

    user.target_cgpa = parsed_values["target_cgpa"]
    db.session.commit()
    return target_rec


@planner_bp.route("/", methods=["GET", "POST"])
def index():
    """Renders planner page with pre-populated marks-based cumulative metrics if authenticated."""
    scale = (
        getattr(current_user, "grading_scale", "gurugram_10")
        if current_user.is_authenticated
        else "gurugram_10"
    )
    scale_obj = get_grading_scale(scale)
    scale_max = Decimal(str(get_scale_max(scale)))
    scale_title = scale_obj.get("name", "10-Point Marks Scale")

    current_cgpa = Decimal("0.00")
    current_marks_obtained = Decimal("0.00")
    current_max_marks = Decimal("0.00")
    latest_sgpa = None
    upcoming_max_marks = Decimal("400.00")
    saved_target_record = None
    saved_target = None
    result = None

    if current_user.is_authenticated:
        semesters = (
            Semester.query.filter_by(user_id=current_user.id)
            .order_by(Semester.semester_number.asc())
            .all()
        )
        if semesters:
            cgpa_data = calculate_cgpa(semesters, scale_name=scale)
            current_cgpa = cgpa_data["cgpa"]
            current_marks_obtained = cgpa_data["cumulative_marks_obtained"]
            current_max_marks = cgpa_data["cumulative_max_marks"]
            latest_sgpa = cgpa_data.get("latest_sgpa")

        saved_target_record = PlannerTarget.query.filter_by(user_id=current_user.id).first()

    if saved_target_record is not None:
        # Always prioritize saved target values over recalculated defaults on reload.
        current_marks_obtained = Decimal(str(saved_target_record.current_marks_obtained))
        current_max_marks = Decimal(str(saved_target_record.current_max_marks))
        target_cgpa = Decimal(str(saved_target_record.target_cgpa))
        upcoming_max_marks = Decimal(str(saved_target_record.upcoming_max_marks))
        if current_max_marks > Decimal("0.00"):
            current_cgpa = ((current_marks_obtained / current_max_marks) * scale_max).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        else:
            current_cgpa = Decimal("0.00")
        saved_target = saved_target_record.to_dict()
    else:
        # Target CGPA resolution when user has not saved a planner target yet.
        if current_user.is_authenticated and getattr(current_user, "target_cgpa", None):
            user_target = Decimal(str(current_user.target_cgpa))
            if scale_max >= Decimal("10.0") and user_target <= Decimal("4.00") and current_cgpa > Decimal("4.00"):
                target_cgpa = min(scale_max, (current_cgpa + Decimal("0.50")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            else:
                target_cgpa = user_target
        elif current_cgpa > Decimal("0.00"):
            target_cgpa = min(scale_max, (current_cgpa + Decimal("0.50")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        else:
            target_cgpa = Decimal("8.50") if scale_max >= Decimal("10.0") else Decimal("3.50")

    if request.method == "POST":
        if request.form.get("action") == "save":
            if not current_user.is_authenticated:
                flash("Please sign in to save your academic target.", "warning")
                return redirect(url_for("auth.login"))
            parsed_values, err_msg = _parse_planner_inputs(request.form, scale_max)
            if err_msg:
                flash(err_msg, "danger")
                return redirect(url_for("planner.index"))
            _upsert_user_target(current_user, parsed_values)
            flash("Your academic target has been saved successfully!", "success")
            return redirect(url_for("planner.index"))

        try:
            if request.form.get("current_marks_obtained") is not None:
                current_marks_obtained = max(Decimal("0.00"), to_decimal(request.form.get("current_marks_obtained")))
            if request.form.get("current_max_marks") is not None:
                current_max_marks = max(Decimal("0.00"), to_decimal(request.form.get("current_max_marks")))
            if current_max_marks > Decimal("0.00"):
                current_cgpa = ((current_marks_obtained / current_max_marks) * scale_max).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            else:
                current_cgpa = Decimal("0.00")
            target_cgpa = to_decimal(request.form.get("target_cgpa", target_cgpa))
            upcoming_max_marks = to_decimal(request.form.get("upcoming_max_marks", upcoming_max_marks))
        except Exception:
            pass

    result = calculate_required_sgpa(
        current_cgpa=current_cgpa,
        current_marks_obtained=current_marks_obtained,
        current_max_marks=current_max_marks,
        target_cgpa=target_cgpa,
        upcoming_max_marks=upcoming_max_marks,
        scale_name=scale,
    )

    return render_template(
        "planner/index.html",
        current_cgpa=current_cgpa,
        current_marks_obtained=current_marks_obtained,
        current_max_marks=current_max_marks,
        latest_sgpa=latest_sgpa,
        target_cgpa=target_cgpa,
        upcoming_max_marks=upcoming_max_marks,
        saved_target=saved_target,
        result=result,
        scale=scale,
        scale_max=float(scale_max),
        scale_title=scale_title,
    )


@planner_bp.route("/save", methods=["POST"])
@login_required
def save_target():
    """Persist or update the authenticated user's What-If planner target parameters."""
    scale = getattr(current_user, "grading_scale", "gurugram_10")
    scale_max = Decimal(str(get_scale_max(scale)))
    wants_json = request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest"
    raw_data = request.get_json(silent=True) if request.is_json else request.form

    parsed_values, err_msg = _parse_planner_inputs(raw_data or {}, scale_max)
    if err_msg:
        if wants_json:
            return jsonify({"success": False, "message": err_msg}), 400
        flash(err_msg, "danger")
        return redirect(url_for("planner.index"))

    target_rec = _upsert_user_target(current_user, parsed_values)

    curr_obt = parsed_values["current_marks_obtained"]
    curr_max = parsed_values["current_max_marks"]
    current_cgpa = (
        ((curr_obt / curr_max) * scale_max).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if curr_max > Decimal("0.00")
        else Decimal("0.00")
    )

    result = calculate_required_sgpa(
        current_cgpa=current_cgpa,
        current_marks_obtained=curr_obt,
        current_max_marks=curr_max,
        target_cgpa=parsed_values["target_cgpa"],
        upcoming_max_marks=parsed_values["upcoming_max_marks"],
        scale_name=scale,
    )

    if wants_json:
        return jsonify({
            "success": True,
            "message": "Your academic target has been saved successfully!",
            "saved_target": target_rec.to_dict(),
            "current_cgpa": float(current_cgpa),
            "result": result,
        })

    flash("Your academic target has been saved successfully!", "success")
    return redirect(url_for("planner.index"))


@planner_bp.route("/api/calculate", methods=["POST"])
def calculate():
    """API endpoint for instantaneous marks-based What-If feasibility calculations."""
    data = request.get_json(silent=True) or {}
    scale = (
        data.get("scale")
        or (getattr(current_user, "grading_scale", "gurugram_10") if current_user.is_authenticated else "gurugram_10")
    )

    result = calculate_required_sgpa(
        current_cgpa=data.get("current_cgpa", 0),
        current_marks_obtained=data.get("current_marks_obtained"),
        current_max_marks=data.get("current_max_marks"),
        target_cgpa=data.get("target_cgpa", 8.5),
        upcoming_max_marks=data.get("upcoming_max_marks", 400),
        scale_name=scale,
    )
    return jsonify(result)

