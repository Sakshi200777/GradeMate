"""
Settings Blueprint.
Manages student account preferences, grading scales, password updates, and academic target CGPA.
"""

from decimal import Decimal

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.semester import Semester
from app.models.user import User
from app.services.grading_service import AVAILABLE_SCALES

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


@settings_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    """Renders and processes student preference updates."""
    if request.method == "POST":
        action = request.form.get("action", "profile")

        if action == "profile":
            full_name = request.form.get("full_name", "").strip()
            grading_scale = request.form.get("grading_scale", "ugc_10")
            target_cgpa_str = request.form.get("target_cgpa", "").strip()

            if full_name:
                current_user.full_name = full_name

            if grading_scale in AVAILABLE_SCALES:
                current_user.grading_scale = grading_scale

            if target_cgpa_str:
                try:
                    target_val = Decimal(target_cgpa_str)
                    current_user.target_cgpa = target_val
                except Exception:
                    pass
            else:
                current_user.target_cgpa = None

            db.session.commit()
            flash("Academic preferences updated successfully.", "success")

        elif action == "password":
            current_pass = request.form.get("current_password", "")
            new_pass = request.form.get("new_password", "")
            confirm_pass = request.form.get("confirm_password", "")

            if not current_user.check_password(current_pass):
                flash("Current password is incorrect.", "danger")
            elif len(new_pass) < 8:
                flash("New password must be at least 8 characters long.", "danger")
            elif new_pass != confirm_pass:
                flash("New passwords do not match.", "danger")
            else:
                current_user.set_password(new_pass)
                db.session.commit()
                flash("Password updated successfully.", "success")

        elif action == "display":
            raw_pct = request.form.get("font_size_percent", 100)
            normalized = User.normalize_font_size_percent(raw_pct)
            current_user.font_size_percent = normalized
            db.session.commit()
            flash(f"Global font size updated to {normalized}%.", "success")

        return redirect(url_for("settings.index"))

    semesters_count = Semester.query.filter_by(user_id=current_user.id).count()

    return render_template(
        "settings/index.html",
        scales=AVAILABLE_SCALES,
        user=current_user,
        semesters_count=semesters_count,
        font_size_percent=current_user.safe_font_size_percent,
    )


@settings_bp.route("/api/font-size", methods=["POST"])
@login_required
def update_font_size():
    """AJAX endpoint for instant live persistence of the user's global font size preference (80%–200%)."""
    payload = request.get_json(silent=True) or {}
    raw_pct = payload.get("font_size_percent", request.form.get("font_size_percent", 100))
    try:
        numeric = float(raw_pct)
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid font size percentage."}), 400

    normalized = User.normalize_font_size_percent(numeric)
    current_user.font_size_percent = normalized
    db.session.commit()
    return jsonify({
        "success": True,
        "font_size_percent": normalized,
        "font_scale": round(normalized / 100.0, 4),
    })
