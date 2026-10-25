"""
GradeMate Routes Package.
Registers and exports blueprints for the application factory.
"""

from app.routes.auth import auth_bp
from app.routes.dashboard import dashboard_bp
from app.routes.landing import landing_bp

__all__ = ["auth_bp", "dashboard_bp", "landing_bp"]
