"""
LeetCode-Inspired To-Do Daily Progress & Activity Calendar Service.
Computes daily goal progress, active streaks, monthly calendar cells,
selected-date completed task details, and annual contribution heatmap data
strictly from persistent TodoTask and DailyTodoActivity database records.
"""

import calendar
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.extensions import db
from app.models.todo import DailyTodoActivity, TodoTask
from app.models.user import User

MIN_DAILY_GOAL = 1
MAX_DAILY_GOAL = 50


def parse_valid_daily_goal(raw_val: Any) -> int | None:
    """
    Validates and parses a positive whole-number daily task target (1..50).
    Strictly rejects booleans, floats/decimals, zero, negative values, and non-numeric strings.
    """
    if raw_val is None or isinstance(raw_val, bool):
        return None
    if isinstance(raw_val, float):
        return None
    if isinstance(raw_val, int):
        return raw_val if MIN_DAILY_GOAL <= raw_val <= MAX_DAILY_GOAL else None

    s = str(raw_val).strip()
    if not s or not s.isdigit():
        return None
    val = int(s)
    return val if MIN_DAILY_GOAL <= val <= MAX_DAILY_GOAL else None


def is_valid_daily_goal(val: Any) -> bool:
    """Returns True iff val is an integer in [MIN_DAILY_GOAL, MAX_DAILY_GOAL]."""
    return isinstance(val, int) and not isinstance(val, bool) and MIN_DAILY_GOAL <= val <= MAX_DAILY_GOAL


def compute_daily_progress_percentage(completed: int, goal: int) -> tuple[float | int, str]:
    """
    Computes capped progress percentage [0, 100] with 2-decimal precision
    (e.g., 1/3 -> 33.33%, 2/3 -> 66.67%, 3/3 -> 100%, 1/2 -> 50%).
    """
    if goal <= 0 or completed <= 0:
        return 0, "0%"
    if completed >= goal:
        return 100, "100%"

    pct_dec = (
        (Decimal(completed) / Decimal(goal)) * Decimal("100")
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if pct_dec >= Decimal("100.00"):
        return 100, "100%"

    if pct_dec == pct_dec.to_integral_value():
        int_val = int(pct_dec)
        return int_val, f"{int_val}%"
    float_val = float(pct_dec)
    return float_val, f"{pct_dec:.2f}%"


def _task_effective_completion_date(task: TodoTask) -> date | None:
    """Returns the calendar date a completed task counts toward, or None if pending."""
    if not task.is_completed:
        return None
    if task.completed_date is not None:
        return task.completed_date
    if task.completed_at is not None:
        return task.completed_at.date()
    return date.today()


def _serialize_task_meta(task: TodoTask) -> dict[str, Any]:
    """Serializes lightweight task details for calendar date inspection."""
    return {
        "id": task.id,
        "title": task.title,
        "category": task.category or "Assignment",
        "priority": task.priority or "Medium",
    }


def _resolve_user_goal(user: User | None) -> int | None:
    """Returns validated user daily goal (1..50), or None if not configured yet."""
    if user is None:
        return None
    return parse_valid_daily_goal(getattr(user, "daily_todo_goal", None))


def sync_daily_activity_for_date(
    user_id: int,
    target_date: date,
    force_goal: int | None = None,
    today: date | None = None,
) -> DailyTodoActivity:
    """
    Recomputes DailyTodoActivity for (user_id, target_date) strictly from
    genuinely completed TodoTask rows so duplicate toggles never inflate counts
    and undoing/deleting tasks immediately removes unmet daily completion ticks.
    """
    current_today = today or date.today()
    user = db.session.get(User, user_id)
    configured_goal = _resolve_user_goal(user)

    completed_tasks = (
        TodoTask.query.filter_by(user_id=user_id, is_completed=True)
        .order_by(TodoTask.completed_at.asc(), TodoTask.id.asc())
        .all()
    )

    seen_ids: set[int] = set()
    matching_tasks: list[TodoTask] = []
    dirty_tasks = False
    for task in completed_tasks:
        eff_date = _task_effective_completion_date(task)
        if eff_date is None:
            continue
        if task.completed_date is None:
            task.completed_date = eff_date
            dirty_tasks = True
        if eff_date == target_date and task.id not in seen_ids:
            seen_ids.add(task.id)
            matching_tasks.append(task)

    activity = DailyTodoActivity.query.filter_by(
        user_id=user_id, activity_date=target_date
    ).first()

    if is_valid_daily_goal(force_goal):
        goal_target = force_goal
    elif target_date == current_today or activity is None or not is_valid_daily_goal(activity.goal_target):
        goal_target = configured_goal or 1
    else:
        goal_target = activity.goal_target

    completed_count = len(matching_tasks)
    is_goal_completed = (completed_count >= goal_target) if (configured_goal is not None or is_valid_daily_goal(force_goal)) else False
    tasks_meta = [_serialize_task_meta(t) for t in matching_tasks]

    if activity is None:
        activity = DailyTodoActivity(
            user_id=user_id,
            activity_date=target_date,
            goal_target=goal_target,
            completed_count=completed_count,
            is_goal_completed=is_goal_completed,
        )
        activity.set_completed_tasks(tasks_meta)
        db.session.add(activity)
    else:
        activity.goal_target = goal_target
        activity.completed_count = completed_count
        activity.is_goal_completed = is_goal_completed
        activity.set_completed_tasks(tasks_meta)

    if dirty_tasks:
        db.session.flush()
    db.session.commit()
    return activity


def sync_all_user_daily_activities(
    user: User, today: date | None = None
) -> dict[date, DailyTodoActivity]:
    """
    Synchronizes all DailyTodoActivity records for a user against actual TodoTask rows.
    Guarantees consistent counts across restarts, multiple devices, undo actions,
    legacy completed tasks, and daily goal edits.
    """
    current_today = today or date.today()
    configured_goal = _resolve_user_goal(user)
    fallback_goal = configured_goal or 1

    completed_tasks = (
        TodoTask.query.filter_by(user_id=user.id, is_completed=True)
        .order_by(TodoTask.completed_at.asc(), TodoTask.id.asc())
        .all()
    )

    tasks_by_date: dict[date, list[TodoTask]] = {}
    seen_ids: set[int] = set()
    dirty = False

    for task in completed_tasks:
        if task.id in seen_ids:
            continue
        seen_ids.add(task.id)
        eff_date = _task_effective_completion_date(task)
        if eff_date is None:
            continue
        if task.completed_date is None:
            task.completed_date = eff_date
            dirty = True
        tasks_by_date.setdefault(eff_date, []).append(task)

    existing_records = DailyTodoActivity.query.filter_by(user_id=user.id).all()
    by_date: dict[date, DailyTodoActivity] = {
        rec.activity_date: rec for rec in existing_records
    }

    all_dates = set(by_date.keys()) | set(tasks_by_date.keys()) | {current_today}
    for d in sorted(all_dates):
        day_tasks = tasks_by_date.get(d, [])
        count = len(day_tasks)
        rec = by_date.get(d)

        if d == current_today:
            goal_target = fallback_goal
        elif rec is not None and is_valid_daily_goal(rec.goal_target):
            goal_target = rec.goal_target
        else:
            goal_target = fallback_goal

        goal_met = (count >= goal_target) if configured_goal is not None else False
        tasks_meta = [_serialize_task_meta(t) for t in day_tasks]

        if rec is None:
            if count == 0 and d != current_today:
                continue
            rec = DailyTodoActivity(
                user_id=user.id,
                activity_date=d,
                goal_target=goal_target,
                completed_count=count,
                is_goal_completed=goal_met,
            )
            rec.set_completed_tasks(tasks_meta)
            db.session.add(rec)
            by_date[d] = rec
            dirty = True
        else:
            new_titles_snapshot = [_serialize_task_meta(t) for t in day_tasks]
            if (
                rec.goal_target != goal_target
                or rec.completed_count != count
                or rec.is_goal_completed != goal_met
                or rec.get_completed_tasks() != new_titles_snapshot
            ):
                rec.goal_target = goal_target
                rec.completed_count = count
                rec.is_goal_completed = goal_met
                rec.set_completed_tasks(new_titles_snapshot)
                dirty = True

    if dirty:
        db.session.commit()

    return by_date


def calculate_streaks(
    activities_by_date: dict[date, DailyTodoActivity], today: date | None = None
) -> tuple[int, int]:
    """
    Computes (current_streak, longest_streak) in consecutive days where daily goal was met.
    Current streak counts backwards from today if today's goal is completed, or from yesterday
    while today is still in progress (LeetCode-style active streak preservation).
    """
    current_today = today or date.today()
    completed_dates = sorted(
        d
        for d, act in activities_by_date.items()
        if act.is_goal_completed and d <= current_today
    )
    if not completed_dates:
        return 0, 0

    completed_set = set(completed_dates)

    # Longest consecutive streak across all recorded history
    longest = 0
    run = 0
    prev_date: date | None = None
    for d in completed_dates:
        if prev_date is not None and d == prev_date + timedelta(days=1):
            run += 1
        else:
            run = 1
        if run > longest:
            longest = run
        prev_date = d

    # Current streak ending today or yesterday
    if current_today in completed_set:
        cursor = current_today
    elif (current_today - timedelta(days=1)) in completed_set:
        cursor = current_today - timedelta(days=1)
    else:
        return 0, longest

    current = 0
    while cursor in completed_set:
        current += 1
        cursor -= timedelta(days=1)

    return current, longest


def build_month_calendar(
    year: int,
    month: int,
    activities_by_date: dict[date, DailyTodoActivity],
    default_goal: int,
    today: date | None = None,
) -> dict[str, Any]:
    """Builds a Sun-Sat monthly calendar matrix with per-date completion metadata."""
    current_today = today or date.today()
    cal = calendar.Calendar(firstweekday=6)  # Sunday first (LeetCode style)
    month_days = cal.monthdatescalendar(year, month)

    first_of_month = date(year, month, 1)
    prev_ref = first_of_month - timedelta(days=1)
    if month == 12:
        next_ref = date(year + 1, 1, 1)
    else:
        next_ref = date(year, month + 1, 1)

    weeks: list[list[dict[str, Any]]] = []
    for week in month_days:
        week_cells = []
        for d in week:
            act = activities_by_date.get(d)
            completed_count = act.completed_count if act else 0
            goal_target = act.goal_target if (act and is_valid_daily_goal(act.goal_target)) else default_goal
            is_goal_completed = bool(act.is_goal_completed) if act else False
            tasks_list = act.get_completed_tasks() if act else []

            week_cells.append({
                "date": d.isoformat(),
                "display_date": d.strftime("%A, %b %d, %Y"),
                "short_date": d.strftime("%b %d, %Y"),
                "day": d.day,
                "in_month": (d.month == month),
                "is_today": (d == current_today),
                "is_future": (d > current_today),
                "goal_target": goal_target,
                "completed_count": completed_count,
                "is_goal_completed": is_goal_completed,
                "completed_tasks": tasks_list,
            })
        weeks.append(week_cells)

    month_completed_days = sum(
        1
        for week in weeks
        for cell in week
        if cell["in_month"] and cell["is_goal_completed"]
    )
    month_active_days = sum(
        1
        for week in weeks
        for cell in week
        if cell["in_month"] and cell["completed_count"] > 0
    )

    return {
        "year": year,
        "month": month,
        "month_name": first_of_month.strftime("%B"),
        "month_label": first_of_month.strftime("%B %Y"),
        "prev_year": prev_ref.year,
        "prev_month": prev_ref.month,
        "next_year": next_ref.year,
        "next_month": next_ref.month,
        "month_completed_days": month_completed_days,
        "month_active_days": month_active_days,
        "weeks": weeks,
    }


def build_activity_heatmap(
    activities_by_date: dict[date, DailyTodoActivity],
    default_goal: int,
    today: date | None = None,
    num_weeks: int = 26,
) -> dict[str, Any]:
    """
    Builds a GitHub/LeetCode-style weekly contribution heatmap ending in the current week.
    Uses 26 weeks (~6 months) so all columns remain crisp and readable without cramping.
    """
    current_today = today or date.today()
    # Align grid start to Sunday of (num_weeks - 1) weeks ago
    days_since_sunday = (current_today.weekday() + 1) % 7
    current_week_sunday = current_today - timedelta(days=days_since_sunday)
    start_date = current_week_sunday - timedelta(weeks=num_weeks - 1)
    end_date = current_week_sunday + timedelta(days=6)

    weeks: list[list[dict[str, Any]]] = []
    month_headers: list[dict[str, Any]] = []
    last_month_seen: int | None = None

    cursor = start_date
    for week_idx in range(num_weeks):
        col: list[dict[str, Any]] = []
        month_label = ""
        for day_offset in range(7):
            d = cursor + timedelta(days=day_offset)
            if d.month != last_month_seen and d <= current_today:
                if day_offset == 0 or d.day <= 7:
                    month_label = d.strftime("%b")
                    last_month_seen = d.month

            act = activities_by_date.get(d)
            count = act.completed_count if act else 0
            goal_target = act.goal_target if (act and is_valid_daily_goal(act.goal_target)) else default_goal
            goal_met = bool(act.is_goal_completed) if act else False

            if d > current_today:
                level = -1
            elif count <= 0:
                level = 0
            elif not goal_met:
                level = 1
            elif count == goal_target:
                level = 2
            elif count == goal_target + 1:
                level = 3
            else:
                level = 4

            col.append({
                "date": d.isoformat(),
                "short_date": d.strftime("%b %d, %Y"),
                "count": count,
                "goal_target": goal_target,
                "is_goal_completed": goal_met,
                "is_today": (d == current_today),
                "is_future": (d > current_today),
                "level": level,
            })
        month_headers.append({"week_index": week_idx, "label": month_label})
        weeks.append(col)
        cursor += timedelta(days=7)

    window_active_days = sum(
        1
        for d, act in activities_by_date.items()
        if start_date <= d <= current_today and act.completed_count > 0
    )

    return {
        "weeks": weeks,
        "month_headers": month_headers,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "window_active_days": window_active_days,
        "num_weeks": num_weeks,
    }


def get_todo_progress_payload(
    user: User,
    year: int | None = None,
    month: int | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    """
    Returns full serialized payload for the LeetCode-inspired To-Do List Progress page
    and real-time synchronization API.
    """
    current_today = today or date.today()
    target_year = year if year and 1970 <= year <= 2100 else current_today.year
    target_month = month if month and 1 <= month <= 12 else current_today.month

    activities_by_date = sync_all_user_daily_activities(user, today=current_today)
    daily_goal = _resolve_user_goal(user)
    needs_goal_setup = daily_goal is None
    effective_goal = daily_goal or 1

    today_activity = activities_by_date.get(current_today)
    completed_today = today_activity.completed_count if today_activity else 0
    remaining_today = max(0, effective_goal - completed_today)
    daily_progress_pct, daily_progress_pct_display = compute_daily_progress_percentage(
        completed_today, effective_goal
    )
    is_today_goal_completed = bool(today_activity.is_goal_completed) if (today_activity and not needs_goal_setup) else False

    current_streak, longest_streak = calculate_streaks(activities_by_date, today=current_today)
    total_active_days = sum(
        1
        for d, act in activities_by_date.items()
        if d <= current_today and act.completed_count > 0
    )
    total_goal_days = sum(
        1
        for d, act in activities_by_date.items()
        if d <= current_today and act.is_goal_completed
    )

    all_tasks = TodoTask.query.filter_by(user_id=user.id).all()
    total_tasks_count = len(all_tasks)
    total_completed_tasks = sum(1 for t in all_tasks if t.is_completed)
    total_pending_tasks = max(0, total_tasks_count - total_completed_tasks)

    calendar_data = build_month_calendar(
        year=target_year,
        month=target_month,
        activities_by_date=activities_by_date,
        default_goal=effective_goal,
        today=current_today,
    )
    heatmap_data = build_activity_heatmap(
        activities_by_date=activities_by_date,
        default_goal=effective_goal,
        today=current_today,
        num_weeks=26,
    )

    # Also build an index map for quick lookup by ISO date in JS
    date_details = {}
    for week in calendar_data["weeks"]:
        for cell in week:
            date_details[cell["date"]] = cell
    for d, act in activities_by_date.items():
        iso = d.isoformat()
        if iso not in date_details:
            date_details[iso] = {
                "date": iso,
                "display_date": d.strftime("%A, %b %d, %Y"),
                "short_date": d.strftime("%b %d, %Y"),
                "day": d.day,
                "in_month": False,
                "is_today": (d == current_today),
                "is_future": (d > current_today),
                "goal_target": act.goal_target,
                "completed_count": act.completed_count,
                "is_goal_completed": bool(act.is_goal_completed),
                "completed_tasks": act.get_completed_tasks(),
            }

    return {
        "needs_goal_setup": needs_goal_setup,
        "daily_goal": daily_goal,
        "effective_goal": effective_goal,
        "today_iso": current_today.isoformat(),
        "today_display": current_today.strftime("%A, %b %d, %Y"),
        "today_completed": completed_today,
        "today_remaining": remaining_today,
        "daily_progress_pct": daily_progress_pct,
        "daily_progress_pct_display": daily_progress_pct_display,
        "min_daily_goal": MIN_DAILY_GOAL,
        "max_daily_goal": MAX_DAILY_GOAL,
        "is_today_goal_completed": is_today_goal_completed,
        "today_tasks": today_activity.get_completed_tasks() if today_activity else [],
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "total_active_days": total_active_days,
        "total_goal_days": total_goal_days,
        "total_completed_tasks": total_completed_tasks,
        "total_pending_tasks": total_pending_tasks,
        "total_tasks_count": total_tasks_count,
        "calendar": calendar_data,
        "heatmap": heatmap_data,
        "date_details": date_details,
    }
