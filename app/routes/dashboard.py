"""
Dashboard Blueprint.
Provides academic summary, interactive charts, GPA trends, and semester analytics.
"""

from datetime import datetime

from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required

from app.models.semester import Semester
from app.services.analytics_service import generate_analytics_data
from app.services.gpa_service import calculate_cgpa

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@login_required
def index():
    """Renders dashboard overview for authenticated student with interactive metrics & charts."""
    semesters = (
        Semester.query.filter_by(user_id=current_user.id)
        .order_by(Semester.semester_number.asc())
        .all()
    )
    scale = getattr(current_user, "grading_scale", "gurugram_10")
    stats = calculate_cgpa(semesters, scale_name=scale)
    analytics = generate_analytics_data(semesters, user=current_user)
    current_time = datetime.now().strftime("%b %d, %Y | %I:%M %p")

    return render_template(
        "dashboard/index.html",
        user=current_user,
        semesters=semesters,
        stats=stats,
        analytics=analytics,
        scale=scale,
        current_time=current_time,
    )


@dashboard_bp.route("/api/analytics")
@login_required
def get_analytics():
    """API endpoint returning time-series trend and grade distributions for charts."""
    semesters = (
        Semester.query.filter_by(user_id=current_user.id)
        .order_by(Semester.semester_number.asc())
        .all()
    )
    data = generate_analytics_data(semesters, user=current_user)
    return jsonify(data)
