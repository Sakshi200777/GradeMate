"""
TodoTask Model Module.
Defines student academic task items, categories, priorities, due dates,
completion status, and productivity reward points.
"""

from datetime import UTC, date, datetime
import json

from app.extensions import db


class TodoTask(db.Model):
    """Student academic task model."""

    __tablename__ = "todo_tasks"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(50), default="Assignment", nullable=False)  # Assignment, Exam Prep, Project, Study, Lab Work
    priority = db.Column(db.String(20), default="Medium", nullable=False)  # High, Medium, Low
    due_date = db.Column(db.Date, nullable=True)
    is_completed = db.Column(db.Boolean, default=False, nullable=False, index=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    completed_date = db.Column(db.Date, nullable=True, index=True)
    points = db.Column(db.Integer, default=10, nullable=False)
    reward_claimed = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    def mark_completed(self, completion_date: date | None = None) -> None:
        """Marks the task as completed and records timestamp and local completion date."""
        self.is_completed = True
        self.completed_at = datetime.now(UTC)
        self.completed_date = completion_date or date.today()

    def mark_pending(self) -> None:
        """Marks the task as incomplete/pending."""
        self.is_completed = False
        self.completed_at = None
        self.completed_date = None

    def __repr__(self) -> str:
        return f"<TodoTask {self.title} (User {self.user_id}, Done: {self.is_completed})>"


class UserMilestoneProgress(db.Model):
    """
    Tracks repeatable task completion milestones for a student.
    Every 5 completed tasks completes a milestone, awards 50 points,
    and resets the milestone cycle counter to 0 for the next milestone.
    """

    __tablename__ = "user_milestone_progress"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False, index=True)
    milestones_completed = db.Column(db.Integer, default=0, nullable=False)
    current_cycle_tasks = db.Column(db.Integer, default=0, nullable=False)
    bonus_points_earned = db.Column(db.Integer, default=0, nullable=False)
    credited_task_ids_json = db.Column(db.Text, default="[]", nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    def get_credited_task_ids(self) -> set[int]:
        """Returns set of task IDs already credited toward milestones."""
        try:
            return set(json.loads(self.credited_task_ids_json or "[]"))
        except Exception:
            return set()

    def set_credited_task_ids(self, task_ids: set[int]) -> None:
        """Serializes set of credited task IDs."""
        self.credited_task_ids_json = json.dumps(sorted(list(task_ids)))

    def __repr__(self) -> str:
        return f"<UserMilestoneProgress User {self.user_id}: {self.current_cycle_tasks}/5 tasks, {self.milestones_completed} completed>"


class UserAchievement(db.Model):
    """
    Persistent record of a student achievement badge with independent progress tracking.
    Guarantees badges and points are preserved permanently once unlocked.
    """

    __tablename__ = "user_achievements"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    badge_id = db.Column(db.String(50), nullable=False, index=True)
    is_unlocked = db.Column(db.Boolean, default=False, nullable=False)
    unlocked_at = db.Column(db.DateTime, nullable=True)
    points_awarded = db.Column(db.Integer, default=0, nullable=False)
    current_progress = db.Column(db.Integer, default=0, nullable=False)
    target_progress = db.Column(db.Integer, default=0, nullable=False)
    credited_task_ids_json = db.Column(db.Text, default="[]", nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("user_id", "badge_id", name="uq_user_badge"),
    )

    def get_credited_task_ids(self) -> set[int]:
        """Returns set of task IDs credited towards this specific badge."""
        try:
            return set(json.loads(self.credited_task_ids_json or "[]"))
        except Exception:
            return set()

    def set_credited_task_ids(self, task_ids: set[int]) -> None:
        """Serializes set of credited task IDs for this badge."""
        self.credited_task_ids_json = json.dumps(sorted(list(task_ids)))

    def __repr__(self) -> str:
        return f"<UserAchievement User {self.user_id}: {self.badge_id} ({self.current_progress}/{self.target_progress}, Unlocked: {self.is_unlocked})>"


class DailyTodoActivity(db.Model):
    """
    Persistent LeetCode-style daily task completion record for a student.
    Stores each date's goal target, completed task count, completion status, and task list.
    """

    __tablename__ = "daily_todo_activities"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    activity_date = db.Column(db.Date, nullable=False, index=True)
    goal_target = db.Column(db.Integer, default=1, nullable=False)
    completed_count = db.Column(db.Integer, default=0, nullable=False)
    is_goal_completed = db.Column(db.Boolean, default=False, nullable=False)
    completed_task_ids_json = db.Column(db.Text, default="[]", nullable=False)
    completed_task_titles_json = db.Column(db.Text, default="[]", nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    __table_args__ = (
        db.UniqueConstraint("user_id", "activity_date", name="uq_daily_todo_user_date"),
    )

    def get_completed_tasks(self) -> list[dict]:
        """Returns list of completed task dicts saved for this date."""
        try:
            data = json.loads(self.completed_task_titles_json or "[]")
            if isinstance(data, list):
                return data
        except Exception:
            pass
        return []

    def set_completed_tasks(self, tasks_meta: list[dict]) -> None:
        """Serializes completed task metadata and IDs for this date."""
        self.completed_task_ids_json = json.dumps([t.get("id") for t in tasks_meta if t.get("id") is not None])
        self.completed_task_titles_json = json.dumps(tasks_meta)

    def __repr__(self) -> str:
        return (
            f"<DailyTodoActivity User {self.user_id} {self.activity_date}: "
            f"{self.completed_count}/{self.goal_target} (Met: {self.is_goal_completed})>"
        )


