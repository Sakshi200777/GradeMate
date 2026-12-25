"""
Database audit script to inspect all users, semesters, subjects, and tasks.
Categorizes records as Genuine vs Sample/Testing data.
"""

import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
db_path = ROOT_DIR / "instance" / "grademate.db"

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
c = conn.cursor()

print("=" * 70)
print("GRADEMATE DATABASE AUDIT: USERS, SEMESTERS, SUBJECTS & TASKS")
print("=" * 70)

users = c.execute("SELECT * FROM users ORDER BY id").fetchall()
for u in users:
    uid = u["id"]
    print(f"\n[USER #{uid}]")
    print(f"  Email:          {u['email']}")
    print(f"  Full Name:      {u['full_name']}")
    print(f"  Student ID:     {u['student_id']}")
    print(f"  College:        {u['college_name']}")
    print(f"  University:     {u['university_name']}")
    print(f"  Branch:         {u['branch']}")
    print(f"  Year/Semester:  Year {u['current_year']}, Semester {u['current_semester']}")
    print(f"  Grading Scale:  {u['grading_scale']}")
    print(f"  Target CGPA:    {u['target_cgpa']}")
    print(f"  Profile Pic:    {u['profile_pic']}")
    print(f"  Created At:     {u['created_at']}")

    sems = c.execute("SELECT * FROM semesters WHERE user_id = ? ORDER BY semester_number", (uid,)).fetchall()
    print(f"  Semesters ({len(sems)}):")
    for s in sems:
        sid = s["id"]
        print(f"    -> Semester #{s['semester_number']} (ID: {sid}) | Term: '{s['academic_term']}' | SGPA: {s['sgpa']} | Credits: {s['total_credits']} | QP: {s['total_grade_points']} | Marks: {s['total_marks_obtained']}/{s['total_max_marks']} ({s['marks_percentage']}%)")
        subs = c.execute("SELECT * FROM subjects WHERE semester_id = ? ORDER BY id", (sid,)).fetchall()
        for sub in subs:
            print(f"        • Course ID {sub['id']:2d}: Code: '{sub['course_code'] or ''}', Name: '{sub['course_name']}', Cr: {sub['credits']}, Grade: {sub['grade_letter']} ({sub['grade_point']} GP), Marks: {sub['marks_obtained']}/{sub['max_marks']}, Pass: {bool(sub['is_pass'])}")

    todos = c.execute("SELECT * FROM todo_tasks WHERE user_id = ? ORDER BY id", (uid,)).fetchall()
    print(f"  Todo Tasks ({len(todos)}):")
    for t in todos:
        print(f"    -> Task #{t['id']}: '{t['title']}' | Category: {t['category']} | Priority: {t['priority']} | Due: {t['due_date']} | Done: {bool(t['is_completed'])} | Points: {t['points']}")

conn.close()
