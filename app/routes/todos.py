"""
Todo & Task Management Blueprint.
Provides comprehensive academic task tracking, due date management,
productivity analytics, and milestone achievement rewards.
"""

from datetime import UTC, date, datetime

from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from app.extensions import db
from app.models.todo import TodoTask
from app.services.reward_service import (
    get_rewards_dashboard_data,
    process_task_toggle,
)
from app.services.todo_progress_service import (
    MAX_DAILY_GOAL,
    MIN_DAILY_GOAL,
    get_todo_progress_payload,
    parse_valid_daily_goal,
    sync_daily_activity_for_date,
)

todos_bp = Blueprint("todos", __name__, url_prefix="/todos")


@todos_bp.route("/")
@login_required
def index():
    """Renders academic to-do task board with filtering and progress summary."""
    status_filter = request.args.get("status", "all")
    category_filter = request.args.get("category", "all")
    priority_filter = request.args.get("priority", "all")

    # Base query for current student
    query = TodoTask.query.filter_by(user_id=current_user.id)

    # Filter by completion status
    if status_filter == "active":
        query = query.filter_by(is_completed=False)
    elif status_filter == "completed":
        query = query.filter_by(is_completed=True)

    # Filter by category
    if category_filter != "all":
        query = query.filter_by(category=category_filter)

    # Filter by priority
    if priority_filter != "all":
        query = query.filter_by(priority=priority_filter)

    # Order by completion (pending first), then priority (High > Medium > Low), then due date
    tasks = query.order_by(
        TodoTask.is_completed.asc(),
        TodoTask.due_date.asc().nullslast(),
        TodoTask.created_at.desc(),
    ).all()

    # Metric & reward summaries for authenticated student
    rewards_data = get_rewards_dashboard_data(current_user.id)

    return render_template(
        "todos/index.html",
        tasks=tasks,
        total_count=rewards_data["total_count"],
        completed_count=rewards_data["completed_count"],
        pending_count=rewards_data["pending_count"],
        completion_rate=rewards_data["completion_rate"],
        total_points=rewards_data["total_points"],
        milestones_completed=rewards_data["milestones_completed"],
        current_cycle_tasks=rewards_data["current_cycle_tasks"],
        status_filter=status_filter,
        category_filter=category_filter,
        priority_filter=priority_filter,
        today=date.today(),
    )


@todos_bp.route("/add", methods=["POST"])
@login_required
def add_task():
    """Adds a new academic task for the current student."""
    title = request.form.get("title", "").strip()
    if not title:
        flash("Task title is required.", "danger")
        return redirect(url_for("todos.index"))

    description = request.form.get("description", "").strip()
    category = request.form.get("category", "Assignment").strip()
    priority = request.form.get("priority", "Medium").strip()
    due_date_str = request.form.get("due_date", "").strip()

    due_date = None
    if due_date_str:
        try:
            due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
        except ValueError:
            due_date = None

    # Points based on priority
    points = 20 if priority == "High" else 15 if priority == "Medium" else 10

    task = TodoTask(
        user_id=current_user.id,
        title=title,
        description=description or None,
        category=category,
        priority=priority,
        due_date=due_date,
        points=points,
    )
    db.session.add(task)
    db.session.commit()

    flash(f"Task '{title}' created successfully! (+{points} pts upon completion)", "success")
    return redirect(url_for("todos.index"))


@todos_bp.route("/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle_task(task_id: int):
    """Toggles completion state of a task and updates productivity points and independent milestones."""
    task = TodoTask.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()

    result = process_task_toggle(current_user.id, task)

    if result.get("milestone_unlocked"):
        flash(
            f"🎉 Milestone {result['milestone_number']} Completed! +{result['milestone_points']} Bonus Points earned!",
            "success",
        )
    for badge in result.get("newly_unlocked_badges", []):
        flash(
            f"🎖️ Achievement Unlocked: {badge['name']} (+{badge['points']} pts)! {badge['description']}",
            "info",
        )
    if not result.get("milestone_unlocked") and not result.get("newly_unlocked_badges"):
        flash(result["message"], "success" if result["is_completed"] else "info")

    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        rewards_data = get_rewards_dashboard_data(current_user.id)
        result["rewards_summary"] = {
            "total_points": rewards_data["total_points"],
            "completed_count": rewards_data["completed_count"],
            "pending_count": rewards_data["pending_count"],
            "completion_rate": rewards_data["completion_rate"],
            "milestones_completed": rewards_data["milestones_completed"],
            "current_cycle_tasks": rewards_data["current_cycle_tasks"],
        }
        return jsonify(result)

    return redirect(request.referrer or url_for("todos.index"))


@todos_bp.route("/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id: int):
    """Deletes an academic task and updates daily calendar activity if it was completed."""
    task = TodoTask.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    title = task.title
    affected_date = (
        (task.completed_date or (task.completed_at.date() if task.completed_at else date.today()))
        if task.is_completed
        else None
    )
    db.session.delete(task)
    db.session.commit()

    if affected_date is not None:
        sync_daily_activity_for_date(current_user.id, affected_date)

    flash(f"Task '{title}' has been deleted.", "info")
    return redirect(request.referrer or url_for("todos.index"))


@todos_bp.route("/progress")
@login_required
def progress():
    """Renders LeetCode-inspired daily progress summary, goal setup, and activity calendar."""
    req_year = request.args.get("year", type=int)
    req_month = request.args.get("month", type=int)

    progress_data = get_todo_progress_payload(current_user, year=req_year, month=req_month)
    rewards_data = get_rewards_dashboard_data(current_user.id)

    return render_template(
        "todos/progress.html",
        progress=progress_data,
        total_count=rewards_data["total_count"],
        completed_count=rewards_data["completed_count"],
        pending_count=rewards_data["pending_count"],
        completion_rate=rewards_data["completion_rate"],
        total_points=rewards_data["total_points"],
    )


@todos_bp.route("/progress/goal", methods=["POST"])
@login_required
def save_daily_goal():
    """Saves or updates the student's custom daily task completion goal (1 to 50 tasks/day)."""
    payload = request.get_json(silent=True) if request.is_json else None
    raw_goal = payload.get("daily_goal") if (payload and "daily_goal" in payload) else request.form.get("daily_goal")

    goal_val = parse_valid_daily_goal(raw_goal)

    if goal_val is None:
        msg = f"Please enter a valid positive whole number between {MIN_DAILY_GOAL} and {MAX_DAILY_GOAL}."
        if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
            return jsonify({"success": False, "error": msg}), 400
        flash(msg, "danger")
        return redirect(url_for("todos.progress"))

    current_user.daily_todo_goal = goal_val
    db.session.commit()
    sync_daily_activity_for_date(current_user.id, date.today(), force_goal=goal_val)

    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        req_year = payload.get("year") if payload else None
        req_month = payload.get("month") if payload else None
        try:
            req_year = int(req_year) if req_year else None
            req_month = int(req_month) if req_month else None
        except (TypeError, ValueError):
            req_year = req_month = None
        updated = get_todo_progress_payload(current_user, year=req_year, month=req_month)
        return jsonify({"success": True, "daily_goal": goal_val, "progress": updated})

    flash(f"Daily academic goal updated to {goal_val} task{'s' if goal_val > 1 else ''} per day!", "success")
    return redirect(url_for("todos.progress"))


@todos_bp.route("/api/progress", methods=["GET"])
@login_required
def api_progress():
    """Returns live daily progress, streaks, monthly calendar, and heatmap JSON."""
    req_year = request.args.get("year", type=int)
    req_month = request.args.get("month", type=int)
    progress_data = get_todo_progress_payload(current_user, year=req_year, month=req_month)
    return jsonify({"success": True, "progress": progress_data})

