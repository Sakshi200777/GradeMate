"""
GradeMate Application Factory.
Constructs, configures, and binds extensions and blueprints to the Flask application.
"""

import os

from flask import Flask, render_template
from flask_login import current_user

from app.config import config_by_name
from app.extensions import csrf, db, login_manager, migrate
from app.models.user import User
from app.routes.auth import auth_bp
from app.routes.calculator import calculator_bp
from app.routes.dashboard import dashboard_bp
from app.routes.landing import landing_bp
from app.routes.planner import planner_bp
from app.routes.profile import profile_bp
from app.routes.reports import reports_bp
from app.routes.semesters import semesters_bp
from app.routes.settings import settings_bp
from app.routes.todos import todos_bp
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

    with app.app_context():
        # Ensure models are imported and tables are created
        from app.models.planner import PlannerTarget  # noqa: F401
        from app.models.semester import Semester  # noqa: F401
        from app.models.subject import Subject  # noqa: F401
        from app.models.todo import DailyTodoActivity, TodoTask, UserAchievement, UserMilestoneProgress  # noqa: F401
        from app.models.user import User
        db.create_all()

        # Ensure upload directories exist safely (handling read-only serverless filesystems)
        try:
            avatars_dir = os.path.join(app.root_path, "static", "uploads", "avatars")
            os.makedirs(avatars_dir, exist_ok=True)
        except Exception:
            pass

        # Safely migrate any new columns for existing SQLite tables
        if db.engine.dialect.name == "sqlite":
            migration_statements = [
                "ALTER TABLE users ADD COLUMN grading_scale VARCHAR(30) DEFAULT 'gurugram_10'",
                "ALTER TABLE users ADD COLUMN target_cgpa NUMERIC(4, 2)",
                "ALTER TABLE users ADD COLUMN font_size_percent INTEGER DEFAULT 100",
                "ALTER TABLE users ADD COLUMN profile_pic VARCHAR(255)",
                "ALTER TABLE users ADD COLUMN avatar_data TEXT",
                "ALTER TABLE users ADD COLUMN student_id VARCHAR(50)",
                "ALTER TABLE users ADD COLUMN registration_number VARCHAR(60)",
                "ALTER TABLE users ADD COLUMN father_name VARCHAR(120)",
                "ALTER TABLE users ADD COLUMN mother_name VARCHAR(120)",
                "ALTER TABLE users ADD COLUMN date_of_birth VARCHAR(30)",
                "ALTER TABLE users ADD COLUMN academic_session VARCHAR(50)",
                "ALTER TABLE users ADD COLUMN exam_type VARCHAR(60)",
                "ALTER TABLE users ADD COLUMN phone VARCHAR(20)",
                "ALTER TABLE users ADD COLUMN college_name VARCHAR(150)",
                "ALTER TABLE users ADD COLUMN university_name VARCHAR(150) DEFAULT 'Gurugram University'",
                "ALTER TABLE users ADD COLUMN course VARCHAR(100) DEFAULT 'B.Tech'",
                "ALTER TABLE users ADD COLUMN branch VARCHAR(120) DEFAULT 'Artificial Intelligence & Machine Learning'",
                "ALTER TABLE users ADD COLUMN current_year INTEGER DEFAULT 2",
                "ALTER TABLE users ADD COLUMN current_semester INTEGER DEFAULT 4",
                "ALTER TABLE users ADD COLUMN admission_year INTEGER DEFAULT 2023",
                "ALTER TABLE users ADD COLUMN bio TEXT",
                "ALTER TABLE subjects ADD COLUMN marks_obtained NUMERIC(6, 2)",
                "ALTER TABLE subjects ADD COLUMN max_marks NUMERIC(6, 2) DEFAULT 100.00",
                "ALTER TABLE subjects ADD COLUMN subject_type VARCHAR(20) DEFAULT 'Theory'",
                "ALTER TABLE subjects ADD COLUMN is_pass BOOLEAN DEFAULT 1",
                "ALTER TABLE subjects ADD COLUMN user_id INTEGER",
                "ALTER TABLE semesters ADD COLUMN total_marks_obtained NUMERIC(8, 2) DEFAULT 0.00",
                "ALTER TABLE semesters ADD COLUMN total_max_marks NUMERIC(8, 2) DEFAULT 0.00",
                "ALTER TABLE semesters ADD COLUMN marks_percentage NUMERIC(5, 2) DEFAULT 0.00",
                "ALTER TABLE semesters ADD COLUMN passed_count INTEGER DEFAULT 0",
                "ALTER TABLE semesters ADD COLUMN failed_count INTEGER DEFAULT 0",
                "ALTER TABLE todo_tasks ADD COLUMN reward_claimed BOOLEAN DEFAULT 0",
                "CREATE TABLE IF NOT EXISTS user_milestone_progress (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER UNIQUE NOT NULL, milestones_completed INTEGER DEFAULT 0, current_cycle_tasks INTEGER DEFAULT 0, bonus_points_earned INTEGER DEFAULT 0, credited_task_ids_json TEXT DEFAULT '[]', created_at DATETIME, updated_at DATETIME)",
                "CREATE TABLE IF NOT EXISTS user_achievements (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, badge_id VARCHAR(50) NOT NULL, is_unlocked BOOLEAN DEFAULT 0, unlocked_at DATETIME, points_awarded INTEGER DEFAULT 0, current_progress INTEGER DEFAULT 0, target_progress INTEGER DEFAULT 0, credited_task_ids_json TEXT DEFAULT '[]', created_at DATETIME, UNIQUE(user_id, badge_id))",
                "ALTER TABLE user_achievements ADD COLUMN current_progress INTEGER DEFAULT 0",
                "ALTER TABLE user_achievements ADD COLUMN target_progress INTEGER DEFAULT 0",
                "ALTER TABLE user_achievements ADD COLUMN credited_task_ids_json TEXT DEFAULT '[]'",
                "ALTER TABLE users ADD COLUMN daily_todo_goal INTEGER",
                "ALTER TABLE todo_tasks ADD COLUMN completed_date DATE",
                "CREATE TABLE IF NOT EXISTS daily_todo_activities (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, activity_date DATE NOT NULL, goal_target INTEGER DEFAULT 1 NOT NULL, completed_count INTEGER DEFAULT 0 NOT NULL, is_goal_completed BOOLEAN DEFAULT 0 NOT NULL, completed_task_ids_json TEXT DEFAULT '[]' NOT NULL, completed_task_titles_json TEXT DEFAULT '[]' NOT NULL, created_at DATETIME, updated_at DATETIME, UNIQUE(user_id, activity_date))",
                "CREATE TABLE IF NOT EXISTS planner_targets (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER UNIQUE NOT NULL, current_marks_obtained NUMERIC(10, 2) NOT NULL DEFAULT 0.00, current_max_marks NUMERIC(10, 2) NOT NULL DEFAULT 0.00, target_cgpa NUMERIC(5, 2) NOT NULL DEFAULT 8.50, upcoming_max_marks NUMERIC(10, 2) NOT NULL DEFAULT 400.00, created_at DATETIME, updated_at DATETIME)",
            ]
            for stmt in migration_statements:
                try:
                    with db.engine.connect() as conn:
                        conn.execute(db.text(stmt))
                        conn.commit()
                except Exception:
                    pass
        elif db.engine.dialect.name == "postgresql":
            pg_migrations = [
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS registration_number VARCHAR(60)",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS father_name VARCHAR(120)",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS mother_name VARCHAR(120)",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS date_of_birth VARCHAR(30)",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS academic_session VARCHAR(50)",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS exam_type VARCHAR(60)",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS daily_todo_goal INTEGER",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_data TEXT",
                "ALTER TABLE todo_tasks ADD COLUMN IF NOT EXISTS completed_date DATE",
                "CREATE TABLE IF NOT EXISTS planner_targets (id SERIAL PRIMARY KEY, user_id INTEGER UNIQUE NOT NULL REFERENCES users(id), current_marks_obtained NUMERIC(10, 2) NOT NULL DEFAULT 0.00, current_max_marks NUMERIC(10, 2) NOT NULL DEFAULT 0.00, target_cgpa NUMERIC(5, 2) NOT NULL DEFAULT 8.50, upcoming_max_marks NUMERIC(10, 2) NOT NULL DEFAULT 400.00, created_at TIMESTAMP, updated_at TIMESTAMP)",
            ]
            for stmt in pg_migrations:
                try:
                    with db.engine.connect() as conn:
                        conn.execute(db.text(stmt))
                        conn.commit()
                except Exception:
                    pass

    # User loader callback for Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register blueprints
    app.register_blueprint(landing_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(semesters_bp)
    app.register_blueprint(calculator_bp)
    app.register_blueprint(planner_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(todos_bp)

    # Global context processor for common metadata
    @app.context_processor
    def inject_global_metadata():
        font_pct = 100
        try:
            if current_user and current_user.is_authenticated:
                font_pct = current_user.safe_font_size_percent
        except Exception:
            font_pct = 100
        return {
            "app_name": app.config.get("APP_NAME", "GradeMate"),
            "app_version": app.config.get("APP_VERSION", "1.0.0"),
            "user_font_size_percent": font_pct,
            "user_font_scale": round(font_pct / 100.0, 4),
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
