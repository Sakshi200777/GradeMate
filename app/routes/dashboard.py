"""
Dashboard Blueprint stub for initial setup.
"""

from flask import Blueprint, render_template

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
def index():
    """Renders dashboard overview."""
    return render_template("dashboard/index.html")
