"""
Landing and Health Blueprint.
Provides public entry page, product overview, and operational health check endpoint.
"""

from flask import Blueprint, jsonify, render_template

landing_bp = Blueprint("landing", __name__)


@landing_bp.route("/")
def index():
    """Renders the landing page."""
    return render_template("landing.html")


@landing_bp.route("/health")
def health():
    """Operational health check endpoint for monitoring and uptime probes."""
    return jsonify(
        {
            "status": "ok",
            "service": "GradeMate",
            "version": "1.0.0",
        }
    ), 200
