"""
GradeMate Database Migration Script.
Transfers verified student records from local SQLite to hosted PostgreSQL (Neon, Supabase, Vercel Postgres).
Usage:
    python scripts/migrate_to_postgres.py --target "postgresql://user:pass@host/dbname?sslmode=require" --genuine-only
"""

import argparse
import base64
import os
import sqlite3
import sys
from datetime import date, datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from app.extensions import db
from app.models.planner import PlannerTarget
from app.models.semester import Semester
from app.models.subject import Subject
from app.models.todo import DailyTodoActivity, TodoTask, UserAchievement, UserMilestoneProgress
from app.models.user import User


def migrate(target_url: str, genuine_only: bool = True, target_user_id: int | None = None):
    print("=" * 65)
    print("GRADEMATE DATABASE MIGRATION ENGINE")
    print("=" * 65)

    local_db_path = ROOT_DIR / "instance" / "grademate.db"
    if not local_db_path.exists():
        print(f"[!] Error: Local SQLite file {local_db_path} not found.")
        sys.exit(1)

    if target_url.startswith("postgres://"):
        target_url = target_url.replace("postgres://", "postgresql://", 1)

    os.environ["DATABASE_URL"] = target_url
    os.environ["FLASK_ENV"] = "production"

    app = create_app("production")

    with app.app_context():
        print("[*] Verifying & initializing remote PostgreSQL schema...")
        db.create_all()

        sqlite_conn = sqlite3.connect(local_db_path)
        sqlite_conn.row_factory = sqlite3.Row
        cur = sqlite_conn.cursor()

        # Determine which users to migrate
        if target_user_id:
            user_filter = f"WHERE id = {int(target_user_id)}"
            print(f"[*] Filtering migration for User ID: {target_user_id}")
        elif genuine_only:
            # Genuine profile: Sakshi (ID 3) with student ID, college, semesters, and tasks
            user_filter = "WHERE id = 3"
            print("[*] Genuine-Only Mode Active: Migrating primary verified student profile (User 3: Sakshi)")
        else:
            user_filter = ""
            print("[*] Migrating all user accounts (including test/sample profiles)")

        user_rows = cur.execute(f"SELECT * FROM users {user_filter}").fetchall()
        migrated_user_ids = [u["id"] for u in user_rows]
        print(f"[*] Found {len(user_rows)} user(s) to migrate: {migrated_user_ids}")

        # 1. Users
        for row in user_rows:
            d = dict(row)
            avatar_data = d.get("avatar_data")
            if not avatar_data and d.get("profile_pic"):
                avatar_path = ROOT_DIR / "app" / "static" / "uploads" / "avatars" / d["profile_pic"]
                if avatar_path.is_file():
                    ext = avatar_path.suffix.lstrip(".").lower()
                    mime_ext = "jpeg" if ext == "jpg" else ext
                    avatar_data = (
                        f"data:image/{mime_ext};base64,"
                        + base64.b64encode(avatar_path.read_bytes()).decode("ascii")
                    )

            existing = db.session.get(User, d["id"])
            if not existing:
                u = User(
                    id=d["id"],
                    email=d["email"],
                    full_name=d["full_name"],
                    password_hash=d["password_hash"],
                    grading_scale=d.get("grading_scale") or "gurugram_10",
                    target_cgpa=d.get("target_cgpa"),
                    font_size_percent=d.get("font_size_percent") or 100,
                    daily_todo_goal=d.get("daily_todo_goal"),
                    profile_pic=d.get("profile_pic"),
                    avatar_data=avatar_data,
                    student_id=d.get("student_id"),
                    registration_number=d.get("registration_number"),
                    father_name=d.get("father_name"),
                    mother_name=d.get("mother_name"),
                    date_of_birth=d.get("date_of_birth"),
                    academic_session=d.get("academic_session"),
                    exam_type=d.get("exam_type"),
                    phone=d.get("phone"),
                    college_name=d.get("college_name"),
                    university_name=d.get("university_name") or "Gurugram University",
                    course=d.get("course") or "B.Tech",
                    branch=d.get("branch") or "Artificial Intelligence & Machine Learning",
                    current_year=d.get("current_year") or 2,
                    current_semester=d.get("current_semester") or 4,
                    admission_year=d.get("admission_year") or 2023,
                    bio=d.get("bio"),
                )
                db.session.add(u)
                print(f"  + Added User #{d['id']}: {d['email']} ({d['full_name']})")
        db.session.commit()

        # 2. Semesters
        placeholders = ",".join(str(uid) for uid in migrated_user_ids)
        sem_rows = cur.execute(
            f"SELECT * FROM semesters WHERE user_id IN ({placeholders}) ORDER BY semester_number"
        ).fetchall()
        migrated_sem_ids = [s["id"] for s in sem_rows]
        print(f"[*] Migrating {len(sem_rows)} semester records...")
        for row in sem_rows:
            d = dict(row)
            existing = db.session.get(Semester, d["id"])
            if not existing:
                s = Semester(
                    id=d["id"],
                    user_id=d["user_id"],
                    semester_number=d["semester_number"],
                    academic_term=d.get("academic_term"),
                    sgpa=d.get("sgpa") or 0.0,
                    total_credits=d.get("total_credits") or 0.0,
                    total_grade_points=d.get("total_grade_points") or 0.0,
                    total_marks_obtained=d.get("total_marks_obtained") or 0.0,
                    total_max_marks=d.get("total_max_marks") or 0.0,
                    marks_percentage=d.get("marks_percentage") or 0.0,
                    passed_count=d.get("passed_count") or 0,
                    failed_count=d.get("failed_count") or 0,
                )
                db.session.add(s)
                print(f"  + Added Semester #{d['semester_number']} (SGPA: {d['sgpa']}, {d['total_credits']} Cr)")
        db.session.commit()

        # 3. Subjects
        if migrated_sem_ids:
            sem_placeholders = ",".join(str(sid) for sid in migrated_sem_ids)
            sub_rows = cur.execute(
                f"SELECT * FROM subjects WHERE semester_id IN ({sem_placeholders}) ORDER BY id"
            ).fetchall()
            print(f"[*] Migrating {len(sub_rows)} course records...")
            for row in sub_rows:
                d = dict(row)
                existing = db.session.get(Subject, d["id"])
                if not existing:
                    sub = Subject(
                        id=d["id"],
                        semester_id=d["semester_id"],
                        user_id=d.get("user_id"),
                        course_code=d.get("course_code"),
                        course_name=d["course_name"],
                        credits=d.get("credits") or 3.0,
                        grade_letter=d["grade_letter"],
                        grade_point=d.get("grade_point") or 0.0,
                        marks_obtained=d.get("marks_obtained"),
                        max_marks=d.get("max_marks") or 100.0,
                        subject_type=d.get("subject_type") or "Theory",
                        is_pass=bool(d.get("is_pass", 1)),
                        is_audit=bool(d.get("is_audit", 0)),
                    )
                    db.session.add(sub)
            db.session.commit()
            print(f"  + Transferred {len(sub_rows)} course records successfully.")

        # 4. Todo Tasks
        todo_rows = cur.execute(
            f"SELECT * FROM todo_tasks WHERE user_id IN ({placeholders}) ORDER BY id"
        ).fetchall()
        print(f"[*] Migrating {len(todo_rows)} todo task records...")
        for row in todo_rows:
            d = dict(row)
            existing = db.session.get(TodoTask, d["id"])
            if not existing:
                comp_date_val = d.get("completed_date")
                comp_date = (
                    date.fromisoformat(str(comp_date_val)[:10])
                    if comp_date_val
                    else None
                )
                t = TodoTask(
                    id=d["id"],
                    user_id=d["user_id"],
                    title=d["title"],
                    description=d.get("description"),
                    category=d.get("category") or "Assignment",
                    priority=d.get("priority") or "Medium",
                    is_completed=bool(d.get("is_completed", 0)),
                    completed_date=comp_date,
                    points=d.get("points") or 10,
                    reward_claimed=bool(d.get("reward_claimed", 0)),
                )
                db.session.add(t)
                print(f"  + Added Task: '{d['title']}' ({d['category']})")
        db.session.commit()

        # 4b. Daily To-Do Activity Calendar History
        try:
            act_rows = cur.execute(
                f"SELECT * FROM daily_todo_activities WHERE user_id IN ({placeholders}) ORDER BY id"
            ).fetchall()
        except Exception:
            act_rows = []
        print(f"[*] Migrating {len(act_rows)} daily todo activity records...")
        for row in act_rows:
            d = dict(row)
            act_date = date.fromisoformat(str(d["activity_date"])[:10])
            if not DailyTodoActivity.query.filter_by(user_id=d["user_id"], activity_date=act_date).first():
                db.session.add(DailyTodoActivity(
                    user_id=d["user_id"],
                    activity_date=act_date,
                    goal_target=d.get("goal_target") or 1,
                    completed_count=d.get("completed_count") or 0,
                    is_goal_completed=bool(d.get("is_goal_completed", 0)),
                    completed_task_ids_json=d.get("completed_task_ids_json") or "[]",
                    completed_task_titles_json=d.get("completed_task_titles_json") or "[]",
                ))
        db.session.commit()

        # 4c. Persistent Planner Targets
        try:
            pt_rows = cur.execute(
                f"SELECT * FROM planner_targets WHERE user_id IN ({placeholders}) ORDER BY id"
            ).fetchall()
        except Exception:
            pt_rows = []
        print(f"[*] Migrating {len(pt_rows)} planner target records...")
        for row in pt_rows:
            d = dict(row)
            if not PlannerTarget.query.filter_by(user_id=d["user_id"]).first():
                db.session.add(PlannerTarget(
                    user_id=d["user_id"],
                    current_marks_obtained=d.get("current_marks_obtained") or 0.00,
                    current_max_marks=d.get("current_max_marks") or 0.00,
                    target_cgpa=d.get("target_cgpa") or 8.50,
                    upcoming_max_marks=d.get("upcoming_max_marks") or 400.00,
                ))
        db.session.commit()

        # 5. Milestone Progress & Achievement Badges
        mp_rows = cur.execute(
            f"SELECT * FROM user_milestone_progress WHERE user_id IN ({placeholders})"
        ).fetchall()
        for row in mp_rows:
            d = dict(row)
            if not UserMilestoneProgress.query.filter_by(user_id=d["user_id"]).first():
                db.session.add(UserMilestoneProgress(
                    user_id=d["user_id"],
                    milestones_completed=d.get("milestones_completed") or 0,
                    current_cycle_tasks=d.get("current_cycle_tasks") or 0,
                    bonus_points_earned=d.get("bonus_points_earned") or 0,
                    credited_task_ids_json=d.get("credited_task_ids_json") or "[]",
                ))
        ach_rows = cur.execute(
            f"SELECT * FROM user_achievements WHERE user_id IN ({placeholders})"
        ).fetchall()
        for row in ach_rows:
            d = dict(row)
            if not UserAchievement.query.filter_by(user_id=d["user_id"], badge_id=d["badge_id"]).first():
                db.session.add(UserAchievement(
                    user_id=d["user_id"],
                    badge_id=d["badge_id"],
                    is_unlocked=bool(d.get("is_unlocked", 0)),
                    points_awarded=d.get("points_awarded") or 0,
                    current_progress=d.get("current_progress") or 0,
                    target_progress=d.get("target_progress") or 0,
                    credited_task_ids_json=d.get("credited_task_ids_json") or "[]",
                ))
        db.session.commit()

        # 6. Advance PostgreSQL SERIAL sequences so future inserts never collide with migrated explicit IDs
        if db.engine.dialect.name == "postgresql":
            for tbl in (
                "users",
                "semesters",
                "subjects",
                "todo_tasks",
                "daily_todo_activities",
                "planner_targets",
                "user_milestone_progress",
                "user_achievements",
            ):
                try:
                    db.session.execute(
                        db.text(f"SELECT setval(pg_get_serial_sequence('{tbl}', 'id'), COALESCE((SELECT MAX(id) FROM {tbl}), 1), true)")
                    )
                except Exception:
                    pass
            db.session.commit()

        sqlite_conn.close()
        print("\n" + "=" * 65)
        print("[✓] DATABASE MIGRATION COMPLETED SUCCESSFULLY!")
        print(f"    Users Migrated:     {len(user_rows)}")
        print(f"    Semesters Migrated: {len(sem_rows)}")
        print(f"    Subjects Migrated:  {len(sub_rows) if migrated_sem_ids else 0}")
        print(f"    Tasks Migrated:     {len(todo_rows)}")
        print("=" * 65)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate local SQLite to hosted PostgreSQL")
    parser.add_argument("--target", required=True, help="PostgreSQL connection string")
    parser.add_argument("--genuine-only", action="store_true", default=True, help="Migrate only genuine student account")
    parser.add_argument("--all", action="store_true", help="Migrate all accounts including test/sample")
    parser.add_argument("--user-id", type=int, help="Migrate a specific user ID")
    args = parser.parse_args()

    genuine = not args.all
    migrate(args.target, genuine_only=genuine, target_user_id=args.user_id)
