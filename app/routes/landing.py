"""
Landing and Health Blueprint.
Provides public entry page, product overview, and operational health check endpoint.
"""

from flask import Blueprint, Response, current_app, jsonify, make_response, render_template, url_for

landing_bp = Blueprint("landing", __name__)


@landing_bp.route("/")
def index():
    """Renders the landing page."""
    return render_template("landing.html")


@landing_bp.route("/health")
def health():
    """Operational health check endpoint for monitoring and uptime probes."""
    db_uri = current_app.config.get("SQLALCHEMY_DATABASE_URI", "")
    db_backend = "postgresql" if db_uri.startswith("postgresql") else "sqlite"
    return jsonify(
        {
            "status": "ok",
            "service": "GradeMate",
            "version": "1.0.0",
            "database_backend": db_backend,
            "database_persistent": db_backend == "postgresql",
        }
    ), 200


@landing_bp.route("/manifest.webmanifest")
def manifest():
    """Serves the PWA Web App Manifest with official GradeMate icons and standalone display metadata."""
    manifest_payload = {
        "name": "GradeMate — Smart Academic Assistant",
        "short_name": "GradeMate",
        "description": "Precision SGPA/CGPA calculator, analytics, What-If planner, and academic task manager.",
        "start_url": "/dashboard/",
        "scope": "/",
        "display": "standalone",
        "orientation": "any",
        "background_color": "#090B1A",
        "theme_color": "#0e0f22",
        "categories": ["education", "productivity"],
        "icons": [
            {
                "src": url_for("static", filename="images/icon-192.png"),
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any",
            },
            {
                "src": url_for("static", filename="images/icon-512.png"),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any",
            },
            {
                "src": url_for("static", filename="images/icon-maskable-512.png"),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "maskable",
            },
        ],
    }
    resp = jsonify(manifest_payload)
    resp.headers["Content-Type"] = "application/manifest+json; charset=utf-8"
    resp.headers["Cache-Control"] = "public, max-age=3600"
    return resp


@landing_bp.route("/sw.js")
def service_worker():
    """Serves the PWA Service Worker at root scope '/'."""
    response: Response = make_response(current_app.send_static_file("js/sw.js"))
    response.headers["Content-Type"] = "application/javascript; charset=utf-8"
    response.headers["Service-Worker-Allowed"] = "/"
    response.headers["Cache-Control"] = "no-cache, max-age=0"
    return response


@landing_bp.route("/offline")
def offline():
    """Serves the offline disconnect fallback page."""
    return render_template("offline.html")
