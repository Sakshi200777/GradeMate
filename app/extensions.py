"""
Flask Extensions Module.
Instantiates extensions without binding to a specific app, preventing circular imports.
"""

from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

# Database ORM
db = SQLAlchemy()

# Database Migrations
migrate = Migrate()

# User Authentication & Session Management
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "info"

# Cross-Site Request Forgery (CSRF) Protection
csrf = CSRFProtect()
