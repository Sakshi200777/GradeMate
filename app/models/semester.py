"""
Semester Model Module.
Defines semester records, total credits, SGPA, and relationships to subjects.
"""

from datetime import UTC, datetime

from app.extensions import db


class Semester(db.Model):
    """Student semester record model."""

    __tablename__ = "semesters"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    semester_number = db.Column(db.Integer, nullable=False)
    academic_term = db.Column(db.String(80), nullable=True)
    sgpa = db.Column(db.Numeric(5, 2), default=0.00, nullable=False)
    total_credits = db.Column(db.Numeric(6, 2), default=0.00, nullable=False)
    total_grade_points = db.Column(db.Numeric(8, 2), default=0.00, nullable=False)
    total_marks_obtained = db.Column(db.Numeric(8, 2), default=0.00, nullable=True)
    total_max_marks = db.Column(db.Numeric(8, 2), default=0.00, nullable=True)
    marks_percentage = db.Column(db.Numeric(5, 2), default=0.00, nullable=True)
    passed_count = db.Column(db.Integer, default=0, nullable=True)
    failed_count = db.Column(db.Integer, default=0, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    subjects = db.relationship(
        "Subject",
        backref="semester",
        lazy="joined",
        cascade="all, delete-orphan",
        order_by="Subject.id",
    )

    def __repr__(self) -> str:
        return f"<Semester {self.semester_number} (User {self.user_id}): SGPA {self.sgpa}>"

