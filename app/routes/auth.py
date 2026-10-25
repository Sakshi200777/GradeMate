"""
Auth Blueprint stub for initial setup.
"""

from flask import Blueprint, render_template

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login")
def login():
    """Renders login page."""
    return render_template("auth/login.html")


@auth_bp.route("/register")
def register():
    """Renders register page."""
    return render_template("auth/register.html")


@auth_bp.route("/logout")
def logout():
    """Handles user logout."""
    return "Logout stub"
