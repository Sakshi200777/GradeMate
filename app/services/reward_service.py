"""
Reward & Milestone Service Module.
Manages sequential independent badge progress, repeatable task completion milestones,
persistent progress counters, and anti-duplicate reward claims.
"""

from datetime import UTC, date, datetime
from typing import Any

from app.extensions import db
from app.models.todo import TodoTask, UserAchievement, UserMilestoneProgress
from app.services.todo_progress_service import sync_daily_activity_for_date

# Milestone Configuration
TASKS_PER_MILESTONE = 5
POINTS_PER_MILESTONE = 50

# Sequential and Independent Achievement Configurations
ACHIEVEMENTS_CONFIG = [
    {
        "id": "task_novice",
        "name": "Task Novice",
        "icon": "sparkles",
        "description": "Complete your first academic task",
        "target": 1,
        "points_reward": 10,
        "category": "sequential",
        "sequence_order": 1,
    },
    {
        "id": "consistent_scholar",
        "name": "Consistent Scholar",
        "icon": "flame",
        "description": "Complete 5 newly assigned academic tasks after Task Novice",
        "target": 5,
        "points_reward": 50,
        "category": "sequential",
        "sequence_order": 2,
    },
    {
        "id": "productivity_master",
        "name": "Productivity Master",
        "icon": "trophy",
        "description": "Complete 10 newly assigned academic tasks after Consistent Scholar",
        "target": 10,
        "points_reward": 100,
        "category": "sequential",
        "sequence_order": 3,
    },
    {
        "id": "high_priority_champion",
        "name": "Priority Champion",
        "icon": "zap",
        "description": "Resolve 3 High-Priority tasks",
        "target": 3,
        "points_reward": 75,
        "category": "high_priority",
    },
    {
        "id": "clean_sweep",
        "name": "Clean Sweep",
        "icon": "check-check",
        "description": "Clear all pending tasks with at least 3 tasks total",
        "target": 3,
        "points_reward": 80,
        "category": "clean_sweep",
    },
    {
        "id": "academic_all_star",
        "name": "Academic All-Star",
        "icon": "crown",
        "description": "Accumulate 100+ Productivity Reward Points",
        "target": 100,
        "points_reward": 150,
        "category": "points",
    },
]


def get_or_create_milestone_progress(user_id: int) -> UserMilestoneProgress:
    """Retrieves or initializes the student's repeatable milestone progress record."""
    progress = UserMilestoneProgress.query.filter_by(user_id=user_id).first()
    if not progress:
        progress = UserMilestoneProgress(
            user_id=user_id,
            milestones_completed=0,
            current_cycle_tasks=0,
            bonus_points_earned=0,
            credited_task_ids_json="[]",
        )
        db.session.add(progress)
        db.session.flush()
    return progress


def get_or_create_user_achievements(user_id: int) -> dict[str, UserAchievement]:
    """
    Retrieves or initializes persistent UserAchievement records for all configured badges.
    If records don't exist yet for an active user with completed tasks,
    replays existing completed tasks chronologically to populate sequential state.
    """
    records = {a.badge_id: a for a in UserAchievement.query.filter_by(user_id=user_id).all()}
    needs_flush = False

    for cfg in ACHIEVEMENTS_CONFIG:
        b_id = cfg["id"]
        if b_id not in records:
            ach = UserAchievement(
                user_id=user_id,
                badge_id=b_id,
                is_unlocked=False,
                current_progress=0,
                target_progress=cfg["target"],
                points_awarded=0,
                credited_task_ids_json="[]",
            )
            db.session.add(ach)
            records[b_id] = ach
            needs_flush = True

    if needs_flush:
        db.session.flush()

        # If user has completed tasks but achievements were unpopulated, backfill sequentially
        completed_tasks = (
            TodoTask.query.filter_by(user_id=user_id, is_completed=True)
            .order_by(TodoTask.completed_at.asc(), TodoTask.id.asc())
            .all()
        )
        if completed_tasks:
            novice = records["task_novice"]
            scholar = records["consistent_scholar"]
            master = records["productivity_master"]
            champ = records["high_priority_champion"]

            novice_ids = set()
            scholar_ids = set()
            master_ids = set()
            champ_ids = set()

            for t in completed_tasks:
                # 1. Sequential chain
                if len(novice_ids) < 1:
                    novice_ids.add(t.id)
                elif len(scholar_ids) < 5:
                    scholar_ids.add(t.id)
                elif len(master_ids) < 10:
                    master_ids.add(t.id)

                # 2. Priority Champion
                if t.priority == "High" and len(champ_ids) < 3:
                    champ_ids.add(t.id)

            novice.set_credited_task_ids(novice_ids)
            novice.current_progress = len(novice_ids)
            if novice.current_progress >= 1:
                novice.is_unlocked = True
                novice.points_awarded = 10
                novice.unlocked_at = datetime.now(UTC)

            scholar.set_credited_task_ids(scholar_ids)
            scholar.current_progress = len(scholar_ids)
            if scholar.current_progress >= 5:
                scholar.is_unlocked = True
                scholar.points_awarded = 50
                scholar.unlocked_at = datetime.now(UTC)

            master.set_credited_task_ids(master_ids)
            master.current_progress = len(master_ids)
            if master.current_progress >= 10:
                master.is_unlocked = True
                master.points_awarded = 100
                master.unlocked_at = datetime.now(UTC)

            champ.set_credited_task_ids(champ_ids)
            champ.current_progress = len(champ_ids)
            if champ.current_progress >= 3:
                champ.is_unlocked = True
                champ.points_awarded = 75
                champ.unlocked_at = datetime.now(UTC)

            db.session.flush()

    return records


def process_task_toggle(user_id: int, task: TodoTask) -> dict[str, Any]:
    """
    Toggles a task's completion state, synchronizes repeatable milestones,
    and advances sequential and independent achievement badges according to strict rules.
    """
    milestone_progress = get_or_create_milestone_progress(user_id)
    achievements = get_or_create_user_achievements(user_id)

    milestone_unlocked = False
    milestone_number = 0
    milestone_points = 0
    newly_unlocked_badges = []

    if task.is_completed:
        # User is marking task pending: recompute activity for that completion date
        prev_date = task.completed_date or (task.completed_at.date() if task.completed_at else date.today())
        task.mark_pending()
        db.session.commit()
        sync_daily_activity_for_date(user_id, prev_date)
        return {
            "success": True,
            "is_completed": False,
            "message": f"Task '{task.title}' marked as pending.",
            "milestone_unlocked": False,
            "newly_unlocked_badges": [],
            "current_cycle_tasks": milestone_progress.current_cycle_tasks,
            "milestones_completed": milestone_progress.milestones_completed,
        }

    # Marking task as completed
    today_date = date.today()
    task.mark_completed(today_date)
    task.reward_claimed = True

    # 1. Repeatable 5-task Milestone Progression
    credited_milestone_tasks = milestone_progress.get_credited_task_ids()
    if task.id not in credited_milestone_tasks:
        credited_milestone_tasks.add(task.id)
        milestone_progress.set_credited_task_ids(credited_milestone_tasks)
        milestone_progress.current_cycle_tasks += 1

        if milestone_progress.current_cycle_tasks >= TASKS_PER_MILESTONE:
            milestone_progress.milestones_completed += 1
            milestone_progress.current_cycle_tasks = 0
            milestone_progress.bonus_points_earned += POINTS_PER_MILESTONE
            milestone_unlocked = True
            milestone_number = milestone_progress.milestones_completed
            milestone_points = POINTS_PER_MILESTONE

    # 2. Sequential Milestone Badge Progression:
    # Task Novice (1 task) -> Consistent Scholar (5 new tasks) -> Productivity Master (10 new tasks)
    novice = achievements["task_novice"]
    scholar = achievements["consistent_scholar"]
    master = achievements["productivity_master"]

    novice_credited = novice.get_credited_task_ids()
    scholar_credited = scholar.get_credited_task_ids()
    master_credited = master.get_credited_task_ids()

    all_sequential_credited = novice_credited | scholar_credited | master_credited

    if task.id not in all_sequential_credited:
        # Route to the current active sequential tier
        if not novice.is_unlocked:
            novice_credited.add(task.id)
            novice.set_credited_task_ids(novice_credited)
            novice.current_progress = len(novice_credited)
            if novice.current_progress >= novice.target_progress:
                novice.is_unlocked = True
                novice.unlocked_at = datetime.now(UTC)
                novice.points_awarded = 10
                newly_unlocked_badges.append({
                    "id": "task_novice",
                    "name": "Task Novice",
                    "points": 10,
                    "description": "Complete your first academic task",
                })

        elif not scholar.is_unlocked:
            scholar_credited.add(task.id)
            scholar.set_credited_task_ids(scholar_credited)
            scholar.current_progress = len(scholar_credited)
            if scholar.current_progress >= scholar.target_progress:
                scholar.is_unlocked = True
                scholar.unlocked_at = datetime.now(UTC)
                scholar.points_awarded = 50
                newly_unlocked_badges.append({
                    "id": "consistent_scholar",
                    "name": "Consistent Scholar",
                    "points": 50,
                    "description": "Complete 5 academic tasks",
                })

        elif not master.is_unlocked:
            master_credited.add(task.id)
            master.set_credited_task_ids(master_credited)
            master.current_progress = len(master_credited)
            if master.current_progress >= master.target_progress:
                master.is_unlocked = True
                master.unlocked_at = datetime.now(UTC)
                master.points_awarded = 100
                newly_unlocked_badges.append({
                    "id": "productivity_master",
                    "name": "Productivity Master",
                    "points": 100,
                    "description": "Complete 10 academic tasks",
                })

    # 3. Independent Priority Champion Badge (High-Priority Tasks Only)
    champ = achievements["high_priority_champion"]
    if task.priority == "High":
        champ_credited = champ.get_credited_task_ids()
        if task.id not in champ_credited and not champ.is_unlocked:
            champ_credited.add(task.id)
            champ.set_credited_task_ids(champ_credited)
            champ.current_progress = len(champ_credited)
            if champ.current_progress >= champ.target_progress:
                champ.is_unlocked = True
                champ.unlocked_at = datetime.now(UTC)
                champ.points_awarded = 75
                newly_unlocked_badges.append({
                    "id": "high_priority_champion",
                    "name": "Priority Champion",
                    "points": 75,
                    "description": "Resolve 3 High-Priority tasks",
                })

    # 4. Clean Sweep: Clear all pending tasks with at least 3 total tasks
    clean_sweep = achievements["clean_sweep"]
    if not clean_sweep.is_unlocked:
        all_user_tasks = TodoTask.query.filter_by(user_id=user_id).all()
        total_tasks = len(all_user_tasks)
        pending_tasks = sum(1 for t in all_user_tasks if not t.is_completed)
        if total_tasks >= clean_sweep.target_progress and pending_tasks == 0:
            clean_sweep.is_unlocked = True
            clean_sweep.unlocked_at = datetime.now(UTC)
            clean_sweep.points_awarded = 80
            clean_sweep.current_progress = total_tasks
            newly_unlocked_badges.append({
                "id": "clean_sweep",
                "name": "Clean Sweep",
                "points": 80,
                "description": "Clear all pending tasks with at least 3 tasks total",
            })

    # 5. Academic All-Star: Accumulate 100+ Productivity Reward Points
    all_star = achievements["academic_all_star"]
    if not all_star.is_unlocked:
        completed_tasks_list = TodoTask.query.filter_by(user_id=user_id, is_completed=True).all()
        base_points = sum(t.points for t in completed_tasks_list)
        badge_points = sum(a.points_awarded for a in achievements.values() if a.is_unlocked)
        total_pts = base_points + milestone_progress.bonus_points_earned + badge_points
        all_star.current_progress = total_pts

        if total_pts >= all_star.target_progress:
            all_star.is_unlocked = True
            all_star.unlocked_at = datetime.now(UTC)
            all_star.points_awarded = 150
            newly_unlocked_badges.append({
                "id": "academic_all_star",
                "name": "Academic All-Star",
                "points": 150,
                "description": "Accumulate 100+ Productivity Reward Points",
            })

    db.session.commit()
    sync_daily_activity_for_date(user_id, today_date)

    return {
        "success": True,
        "is_completed": True,
        "task_points": task.points,
        "message": f"Task '{task.title}' completed! +{task.points} pts earned!",
        "milestone_unlocked": milestone_unlocked,
        "milestone_number": milestone_number,
        "milestone_points": milestone_points,
        "newly_unlocked_badges": newly_unlocked_badges,
        "current_cycle_tasks": milestone_progress.current_cycle_tasks,
        "milestones_completed": milestone_progress.milestones_completed,
    }


def get_rewards_dashboard_data(user_id: int) -> dict[str, Any]:
    """
    Compiles sequential milestone badge states, repeatable milestone timelines,
    and productivity analytics directly from persistent database records.
    """
    milestone_progress = get_or_create_milestone_progress(user_id)
    achievements = get_or_create_user_achievements(user_id)

    all_user_tasks = TodoTask.query.filter_by(user_id=user_id).order_by(TodoTask.created_at.desc()).all()
    completed_tasks = [t for t in all_user_tasks if t.is_completed]

    total_count = len(all_user_tasks)
    completed_count = len(completed_tasks)
    pending_count = total_count - completed_count
    completion_rate = round((completed_count / total_count * 100), 1) if total_count > 0 else 0
    high_priority_completed = sum(1 for t in completed_tasks if t.priority == "High")

    base_task_points = sum(t.points for t in completed_tasks)
    badge_bonus_points = sum(a.points_awarded for a in achievements.values() if a.is_unlocked)
    total_points = base_task_points + milestone_progress.bonus_points_earned + badge_bonus_points

    completed_dates = {t.completed_at.date() for t in completed_tasks if t.completed_at}
    streak_days = len(completed_dates)

    # 1. Repeatable Milestones Timeline
    completed_milestones = milestone_progress.milestones_completed
    current_cycle_tasks = milestone_progress.current_cycle_tasks
    milestones_display = []

    start_history = max(1, completed_milestones - 1)
    for m_num in range(start_history, completed_milestones + 1):
        milestones_display.append({
            "number": m_num,
            "title": f"Milestone {m_num}",
            "tasks_completed": TASKS_PER_MILESTONE,
            "tasks_target": TASKS_PER_MILESTONE,
            "progress_pct": 100.0,
            "status": "completed",
            "status_label": "Completed",
            "reward_points": POINTS_PER_MILESTONE,
            "is_active": False,
            "is_locked": False,
        })

    active_m_num = completed_milestones + 1
    active_pct = round((current_cycle_tasks / TASKS_PER_MILESTONE) * 100, 1)
    milestones_display.append({
        "number": active_m_num,
        "title": f"Milestone {active_m_num}",
        "tasks_completed": current_cycle_tasks,
        "tasks_target": TASKS_PER_MILESTONE,
        "progress_pct": active_pct,
        "status": "active",
        "status_label": "In Progress",
        "reward_points": POINTS_PER_MILESTONE,
        "is_active": True,
        "is_locked": False,
    })

    next_m_num = active_m_num + 1
    milestones_display.append({
        "number": next_m_num,
        "title": f"Milestone {next_m_num}",
        "tasks_completed": 0,
        "tasks_target": TASKS_PER_MILESTONE,
        "progress_pct": 0.0,
        "status": "locked",
        "status_label": f"Locked until Milestone {active_m_num} is completed",
        "reward_points": POINTS_PER_MILESTONE,
        "is_active": False,
        "is_locked": True,
    })

    # 2. Sequential & Independent Badges Representation
    badges = []
    novice = achievements["task_novice"]
    scholar = achievements["consistent_scholar"]
    master = achievements["productivity_master"]
    champ = achievements["high_priority_champion"]
    clean_sweep = achievements["clean_sweep"]
    all_star = achievements["academic_all_star"]

    for cfg in ACHIEVEMENTS_CONFIG:
        b_id = cfg["id"]
        ach = achievements[b_id]
        target_val = cfg["target"]
        unlocked = ach.is_unlocked
        unlocked_at = ach.unlocked_at.strftime("%b %d, %Y") if (ach.unlocked_at and unlocked) else None

        if b_id == "task_novice":
            curr_val = 1 if unlocked else ach.current_progress
            progress_str = f"{curr_val}/{target_val} tasks"
            progress_pct = 100.0 if unlocked else round((curr_val / target_val) * 100, 1)
            status = "unlocked" if unlocked else "active"
            status_label = "Unlocked ✨" if unlocked else "In Progress"

        elif b_id == "consistent_scholar":
            curr_val = target_val if unlocked else ach.current_progress
            progress_str = f"{curr_val}/{target_val} tasks"
            progress_pct = 100.0 if unlocked else round((curr_val / target_val) * 100, 1)
            if unlocked:
                status = "unlocked"
                status_label = "Unlocked ✨"
            elif novice.is_unlocked:
                status = "active"
                status_label = "In Progress"
            else:
                status = "locked"
                status_label = "Locked 0/5 (Unlocks after Task Novice)"

        elif b_id == "productivity_master":
            curr_val = target_val if unlocked else ach.current_progress
            progress_str = f"{curr_val}/{target_val} tasks"
            progress_pct = 100.0 if unlocked else round((curr_val / target_val) * 100, 1)
            if unlocked:
                status = "unlocked"
                status_label = "Unlocked ✨"
            elif scholar.is_unlocked:
                status = "active"
                status_label = "In Progress"
            else:
                status = "locked"
                status_label = "Locked 0/10"

        elif b_id == "high_priority_champion":
            curr_val = target_val if unlocked else ach.current_progress
            progress_str = f"{curr_val}/{target_val} high-priority"
            progress_pct = 100.0 if unlocked else round((curr_val / target_val) * 100, 1)
            status = "unlocked" if unlocked else ("active" if curr_val > 0 else "locked")
            status_label = "Unlocked ✨" if unlocked else ("In Progress" if curr_val > 0 else "Locked (0/3)")

        elif b_id == "clean_sweep":
            if unlocked:
                curr_val = total_count
                progress_str = "All Clear! (100%)"
                progress_pct = 100.0
                status = "unlocked"
                status_label = "Unlocked ✨"
            else:
                if total_count < target_val:
                    curr_val = total_count
                    progress_str = f"{total_count}/{target_val} tasks created"
                    progress_pct = round((total_count / target_val) * 50, 1)
                    status = "locked"
                    status_label = "Locked (Need 3 tasks minimum)"
                elif pending_count > 0:
                    curr_val = total_count - pending_count
                    progress_str = f"{pending_count} pending left"
                    progress_pct = round(((total_count - pending_count) / total_count) * 100, 1)
                    status = "active"
                    status_label = "In Progress"
                else:
                    curr_val = total_count
                    progress_str = "All Clear! (100%)"
                    progress_pct = 100.0
                    status = "unlocked"
                    status_label = "Unlocked ✨"

        elif b_id == "academic_all_star":
            curr_val = total_points
            ach.current_progress = total_points
            if unlocked or total_points >= target_val:
                progress_str = f"{min(target_val, total_points)}/{target_val} pts"
                progress_pct = 100.0
                status = "unlocked"
                status_label = "Unlocked ✨"
            else:
                progress_str = f"{min(target_val, total_points)}/{target_val} pts"
                progress_pct = round((min(target_val, total_points) / target_val) * 100, 1)
                status = "active" if total_points > 0 else "locked"
                status_label = "In Progress" if total_points > 0 else "Locked"

        badges.append({
            "id": b_id,
            "name": cfg["name"],
            "icon": cfg["icon"],
            "description": cfg["description"],
            "unlocked": unlocked,
            "status": status,
            "status_label": status_label,
            "current_value": curr_val,
            "target_value": target_val,
            "progress": progress_str,
            "progress_pct": progress_pct,
            "points_reward": cfg["points_reward"],
            "unlocked_at": unlocked_at,
        })

    unlocked_badge_count = sum(1 for b in badges if b["unlocked"])

    return {
        "total_count": total_count,
        "completed_count": completed_count,
        "pending_count": pending_count,
        "completion_rate": completion_rate,
        "high_priority_completed": high_priority_completed,
        "base_task_points": base_task_points,
        "milestone_bonus_points": milestone_progress.bonus_points_earned,
        "badge_bonus_points": badge_bonus_points,
        "total_points": total_points,
        "streak_days": streak_days,
        "milestones_completed": completed_milestones,
        "current_cycle_tasks": current_cycle_tasks,
        "milestones_display": milestones_display,
        "badges": badges,
        "unlocked_badge_count": unlocked_badge_count,
        "tasks_per_milestone": TASKS_PER_MILESTONE,
        "points_per_milestone": POINTS_PER_MILESTONE,
    }
