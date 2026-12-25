"""
GradeMate Routes Package.
Blueprints for authentication, dashboard, semesters, calculator, planner, reports, and settings.
"""

from app.routes.auth import auth_bp
from app.routes.calculator import calculator_bp
from app.routes.dashboard import dashboard_bp
from app.routes.landing import landing_bp
from app.routes.planner import planner_bp
from app.routes.reports import reports_bp
from app.routes.semesters import semesters_bp
from app.routes.settings import settings_bp

__all__ = [
    "landing_bp",
    "auth_bp",
    "dashboard_bp",
    "semesters_bp",
    "calculator_bp",
    "planner_bp",
    "reports_bp",
    "settings_bp",
]
