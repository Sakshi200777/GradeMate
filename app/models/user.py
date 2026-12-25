"""
User Model Module.
Defines student user account schema, authentication credentials, and helpers.
"""

from datetime import UTC, datetime
import os

from flask import current_app, url_for
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class User(UserMixin, db.Model):
    """Student user account model with extended academic profile information."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    grading_scale = db.Column(db.String(30), default="gurugram_10", nullable=False)
    target_cgpa = db.Column(db.Numeric(4, 2), nullable=True)
    font_size_percent = db.Column(db.Integer, default=100, nullable=False)
    daily_todo_goal = db.Column(db.Integer, nullable=True)  # 1 or 2 tasks/day once set by user

    # Student Profile Fields
    profile_pic = db.Column(db.String(255), nullable=True)
    avatar_data = db.Column(db.Text, nullable=True)  # Persistent base64 data URI for serverless deployments
    student_id = db.Column(db.String(50), nullable=True)  # University Roll Number
    registration_number = db.Column(db.String(60), nullable=True)
    father_name = db.Column(db.String(120), nullable=True)
    mother_name = db.Column(db.String(120), nullable=True)
    date_of_birth = db.Column(db.String(30), nullable=True)
    academic_session = db.Column(db.String(50), nullable=True)
    exam_type = db.Column(db.String(60), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    college_name = db.Column(db.String(150), nullable=True)
    university_name = db.Column(db.String(150), default="Gurugram University", nullable=False)
    course = db.Column(db.String(100), default="B.Tech", nullable=False)
    branch = db.Column(db.String(120), default="Artificial Intelligence & Machine Learning", nullable=False)
    current_year = db.Column(db.Integer, default=2, nullable=False)
    current_semester = db.Column(db.Integer, default=4, nullable=False)
    admission_year = db.Column(db.Integer, default=2023, nullable=False)
    bio = db.Column(db.Text, nullable=True)

    semesters = db.relationship(
        "Semester",
        backref="student",
        lazy="dynamic",
        cascade="all, delete-orphan",
        order_by="Semester.semester_number",
    )

    tasks = db.relationship(
        "TodoTask",
        backref="student",
        lazy="dynamic",
        cascade="all, delete-orphan",
        order_by="TodoTask.created_at.desc()",
    )

    def set_password(self, password: str) -> None:
        """Hashes and sets the user's password using salted Werkzeug hashing."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verifies a candidate password against the stored secure hash."""
        return check_password_hash(self.password_hash, password)

    @property
    def avatar_url(self) -> str | None:
        """Returns the public static URL or persistent data URI for the student's avatar image."""
        if self.profile_pic:
            # Check if file exists in local upload directory
            avatar_path = os.path.join(
                current_app.root_path, "static", "uploads", "avatars", self.profile_pic
            )
            if os.path.isfile(avatar_path):
                return url_for("static", filename=f"uploads/avatars/{self.profile_pic}")
        if self.avatar_data:
            return self.avatar_data
        return None

    @property
    def initials(self) -> str:
        """Returns uppercase 1 or 2 letter initials for fallback avatar generation."""
        if not self.full_name:
            return "GM"
        parts = self.full_name.strip().split()
        if len(parts) >= 2:
            return f"{parts[0][0]}{parts[-1][0]}".upper()
        return self.full_name[:2].upper()

    @property
    def display_roll_number(self) -> str:
        """Returns the formal university roll number or a formatted fallback identifier."""
        if self.student_id and self.student_id.strip():
            return self.student_id.strip()
        admission = self.admission_year or 2023
        return f"GU-{admission}-AIML-{self.id:04d}"

    def __repr__(self) -> str:
        return f"<User {self.email}>"

    @staticmethod
    def normalize_font_size_percent(value) -> int:
        """Clamp and normalize a font size percentage cleanly within 80%–200% (default 100%)."""
        try:
            parsed = int(round(float(value)))
        except (TypeError, ValueError):
            return 100
        return max(80, min(200, parsed))

    @property
    def safe_font_size_percent(self) -> int:
        """Returns a validated global font size percentage between 80 and 200."""
        if self.font_size_percent is None:
            return 100
        return self.normalize_font_size_percent(self.font_size_percent)
