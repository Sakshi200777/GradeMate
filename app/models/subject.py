"""
Subject / Course Model Module.
Defines individual courses taken within a semester, their credits, and grades.
"""

from app.extensions import db


class Subject(db.Model):
    """Subject course record model."""

    __tablename__ = "subjects"

    id = db.Column(db.Integer, primary_key=True)
    semester_id = db.Column(db.Integer, db.ForeignKey("semesters.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    course_code = db.Column(db.String(30), nullable=True)
    course_name = db.Column(db.String(150), nullable=False)
    credits = db.Column(db.Numeric(5, 2), nullable=False, default=3.00)
    grade_letter = db.Column(db.String(10), nullable=False)
    grade_point = db.Column(db.Numeric(5, 2), nullable=False, default=0.00)
    marks_obtained = db.Column(db.Numeric(6, 2), nullable=True)
    max_marks = db.Column(db.Numeric(6, 2), nullable=True, default=100.00)
    subject_type = db.Column(db.String(20), default="Theory", nullable=False)  # Theory, Practical, Audit
    is_pass = db.Column(db.Boolean, default=True, nullable=False)
    is_audit = db.Column(db.Boolean, default=False, nullable=False)

    def to_dict(self) -> dict:
        """Serializes subject to dictionary for API and calculator consumption."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "semester_id": self.semester_id,
            "course_code": self.course_code or "",
            "course_name": self.course_name,
            "credits": float(self.credits) if self.credits is not None else 3.0,
            "marks_obtained": float(self.marks_obtained) if self.marks_obtained is not None else None,
            "max_marks": float(self.max_marks) if self.max_marks is not None else 100.0,
            "grade_letter": self.grade_letter,
            "grade_point": float(self.grade_point) if self.grade_point is not None else 0.0,
            "subject_type": self.subject_type,
            "is_pass": self.is_pass,
            "is_audit": self.is_audit,
        }

    def __repr__(self) -> str:
        return f"<Subject {self.course_name} ({self.grade_letter}): {self.credits} credits>"

