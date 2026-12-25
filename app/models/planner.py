"""
Planner Target Model Module.
Persists each authenticated student's What-If Academic Planner target parameters.
"""

from datetime import UTC, datetime

from app.extensions import db


class PlannerTarget(db.Model):
    """Saved What-If Academic Planner parameters linked to a user."""

    __tablename__ = "planner_targets"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        unique=True,
        nullable=False,
        index=True,
    )
    current_marks_obtained = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    current_max_marks = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    target_cgpa = db.Column(db.Numeric(5, 2), nullable=False, default=8.50)
    upcoming_max_marks = db.Column(db.Numeric(10, 2), nullable=False, default=400.00)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    user = db.relationship(
        "User",
        backref=db.backref("planner_target", uselist=False, cascade="all, delete-orphan"),
    )

    def to_dict(self):
        """Serialize saved planner parameters for templates and JSON API responses."""
        updated = self.updated_at or self.created_at
        if updated and updated.tzinfo is None:
            updated = updated.replace(tzinfo=UTC)
        return {
            "id": self.id,
            "user_id": self.user_id,
            "current_marks_obtained": float(self.current_marks_obtained),
            "current_max_marks": float(self.current_max_marks),
            "target_cgpa": float(self.target_cgpa),
            "upcoming_max_marks": float(self.upcoming_max_marks),
            "updated_at_iso": updated.isoformat() if updated else None,
            "updated_at_display": updated.strftime("%d %b %Y, %H:%M UTC") if updated else None,
        }

    def __repr__(self):
        return f"<PlannerTarget user_id={self.user_id} target_cgpa={self.target_cgpa}>"
