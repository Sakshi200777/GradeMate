"""
GradeMate Application Factory.
Constructs, configures, and binds extensions and blueprints to the Flask application.
"""

import os

from flask import Flask, render_template

from app.config import config_by_name
from app.extensions import csrf, db, login_manager, migrate
from app.models.user import User
from app.routes.auth import auth_bp
from app.routes.dashboard import dashboard_bp
from app.routes.landing import landing_bp
from app.utils.security import apply_security_headers


def create_app(config_name=None):
    """
    Application factory creating and configuring a Flask app instance.

    :param config_name: 'development', 'testing', or 'production'
    :return: Configured Flask application instance
    """
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__, instance_relative_config=True)

    # Load configuration
    config_class = config_by_name.get(config_name, config_by_name["default"])
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # User loader callback for Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register blueprints
    app.register_blueprint(landing_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)

    # Global context processor for common metadata
    @app.context_processor
    def inject_global_metadata():
        return {
            "app_name": app.config.get("APP_NAME", "GradeMate"),
            "app_version": app.config.get("APP_VERSION", "1.0.0"),
        }

    # Security Headers Hook
    @app.after_request
    def set_security_headers(response):
        if app.config.get("SECURITY_HEADERS_ENABLED", True):
            return apply_security_headers(response)
        return response

    # Custom Error Handlers
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        return render_template("errors/500.html"), 500

    return app
