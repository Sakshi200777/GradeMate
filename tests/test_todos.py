"""
Tests for To-Do List & Productivity Blueprint.
Verifies task creation, toggle completion, deletion, category/priority filters,
progress analytics, rewards milestones, and student data isolation.
"""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.extensions import db
from app.models.todo import TodoTask
from app.models.user import User


@pytest.fixture
def auth_student(client):
    """Creates and logs in a test student."""
    user = User(
        email="todo.student@gurugramuniv.ac.in",
        full_name="Sakshi Saini",
        grading_scale="gurugram_10",
        target_cgpa=Decimal("9.00"),
    )
    user.set_password("SecurePass123!")
    db.session.add(user)
    db.session.commit()

    # Login
    client.post(
        "/auth/login",
        data={"email": "todo.student@gurugramuniv.ac.in", "password": "SecurePass123!"},
        follow_redirects=True,
    )
    return user


def test_todos_require_login(client):
    """Anonymous visitors should be redirected to login for both todos and progress."""
    r1 = client.get("/todos/", follow_redirects=False)
    assert r1.status_code == 302
    assert "/auth/login" in r1.headers["Location"]

    r2 = client.get("/todos/progress", follow_redirects=False)
    assert r2.status_code == 302
    assert "/auth/login" in r2.headers["Location"]


def test_todos_index_renders(client, auth_student):
    """Authenticated student can view the task management board."""
    response = client.get("/todos/")
    assert response.status_code == 200
    assert b"Academic Tasks &amp; Deadlines" in response.data or b"Academic Tasks" in response.data
    assert b"Create Academic Task" in response.data


def test_add_task_success(client, auth_student, app):
    """Adding a task persists it in the database with appropriate priority points."""
    due = (date.today() + timedelta(days=3)).strftime("%Y-%m-%d")
    response = client.post(
        "/todos/add",
        data={
            "title": "Machine Learning Lab 4 Submission",
            "description": "Implement CNN model in PyTorch",
            "category": "Assignment",
            "priority": "High",
            "due_date": due,
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"created successfully" in response.data

    with app.app_context():
        task = TodoTask.query.filter_by(user_id=auth_student.id, title="Machine Learning Lab 4 Submission").first()
        assert task is not None
        assert task.category == "Assignment"
        assert task.priority == "High"
        assert task.points == 20  # High priority points
        assert task.is_completed is False


def test_toggle_task_completion(client, auth_student, app):
    """Toggling a task marks it completed, assigns completed_at, and then toggles back to pending."""
    with app.app_context():
        task = TodoTask(
            user_id=auth_student.id,
            title="Database Normalization Quiz Prep",
            category="Exam Prep",
            priority="Medium",
            points=15,
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    # 1. Toggle to completed
    res1 = client.post(f"/todos/{task_id}/toggle", follow_redirects=True)
    assert res1.status_code == 200

    with app.app_context():
        t = db.session.get(TodoTask, task_id)
        assert t.is_completed is True
        assert t.completed_at is not None

    # 2. Toggle back to pending
    res2 = client.post(f"/todos/{task_id}/toggle", follow_redirects=True)
    assert res2.status_code == 200

    with app.app_context():
        t = db.session.get(TodoTask, task_id)
        assert t.is_completed is False
        assert t.completed_at is None


def test_delete_task(client, auth_student, app):
    """Deleting a task removes it from database."""
    with app.app_context():
        task = TodoTask(
            user_id=auth_student.id,
            title="Task to delete",
            category="Study",
            priority="Low",
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    del_res = client.post(f"/todos/{task_id}/delete", follow_redirects=True)
    assert del_res.status_code == 200

    with app.app_context():
        t = db.session.get(TodoTask, task_id)
        assert t is None


def test_todos_progress_and_rewards_page(client, auth_student, app):
    """LeetCode-inspired To-Do Daily Progress page prompts goal setup once and tracks completions."""
    with app.app_context():
        t1 = TodoTask(user_id=auth_student.id, title="Complete DBMS assignment", category="Assignment", priority="High", points=20)
        t1.mark_completed()
        t2 = TodoTask(user_id=auth_student.id, title="Practice Python programming", category="Project", priority="Medium", points=15)
        t2.mark_completed()
        t3 = TodoTask(user_id=auth_student.id, title="Revise Digital Electronics", category="Study", priority="Low", points=10)
        db.session.add_all([t1, t2, t3])
        db.session.commit()

    # First visit shows first-time custom numeric daily goal setup modal (without fixed 1/2 cards)
    response = client.get("/todos/progress")
    assert response.status_code == 200
    assert b"Set Your Daily Academic Goal" in response.data
    assert b"How many academic tasks do you want to complete every day?" in response.data
    assert b'id="dailyGoalNumberInput"' in response.data
    assert b'min="1"' in response.data
    assert b'max="50"' in response.data
    assert b"One Task Per Day" not in response.data
    assert b"Two Tasks Per Day" not in response.data
    assert b"goal-modal-backdrop is-open" in response.data
    assert b"Daily Progress Summary" in response.data
    assert b"Activity Heatmap" in response.data
    assert b"Change Daily Goal" in response.data


def test_custom_daily_goal_validation_and_targets_1_2_3_5_10(client, auth_student, app):
    """
    Verifies custom daily task targets (1, 2, 3, 5, 10) and strict input validation:
    - Rejects 0, negative numbers, decimals/floats, text, empty values, and > 50
    - Exact percentage precision (e.g. 1/3 -> 33.33%, 2/3 -> 66.67%, 3/3 -> 100%)
    - Calendar tick appears ONLY after reaching the selected target
    - Changing target works immediately while preserving history and persisting across logout/login
    """
    # 1. Input validation rejects invalid targets
    for bad_val in [0, -1, -10, 1.5, "3.5", "2.0", "abc", "", None, 51, 100]:
        bad_resp = client.post(
            "/todos/progress/goal",
            json={"daily_goal": bad_val},
            headers={"X-Requested-With": "XMLHttpRequest"},
        )
        assert bad_resp.status_code == 400, f"Should reject {bad_val!r}"
        assert bad_resp.get_json()["success"] is False

    # 2. Set custom daily target = 3 tasks/day
    r3 = client.post(
        "/todos/progress/goal",
        json={"daily_goal": 3},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert r3.status_code == 200
    assert r3.get_json()["daily_goal"] == 3

    # Create 10 academic tasks
    task_ids = []
    for i in range(1, 11):
        client.post(
            "/todos/add",
            data={"title": f"Academic Task {i}", "category": "Study", "priority": "Medium"},
            follow_redirects=True,
        )
    with app.app_context():
        task_ids = [t.id for t in TodoTask.query.filter_by(user_id=auth_student.id).order_by(TodoTask.id.asc()).all()]
        assert len(task_ids) == 10

    # Target = 3: 1 task -> 33.33% (no tick), 2 tasks -> 66.67% (no tick), 3 tasks -> 100% (green tick!)
    client.post(f"/todos/{task_ids[0]}/toggle")
    p3_1 = client.get("/todos/api/progress").get_json()["progress"]
    assert p3_1["today_completed"] == 1
    assert p3_1["daily_progress_pct"] == 33.33
    assert p3_1["daily_progress_pct_display"] == "33.33%"
    assert p3_1["is_today_goal_completed"] is False
    assert p3_1["date_details"][p3_1["today_iso"]]["is_goal_completed"] is False

    client.post(f"/todos/{task_ids[1]}/toggle")
    p3_2 = client.get("/todos/api/progress").get_json()["progress"]
    assert p3_2["today_completed"] == 2
    assert p3_2["daily_progress_pct"] == 66.67
    assert p3_2["daily_progress_pct_display"] == "66.67%"
    assert p3_2["is_today_goal_completed"] is False

    client.post(f"/todos/{task_ids[2]}/toggle")
    p3_3 = client.get("/todos/api/progress").get_json()["progress"]
    assert p3_3["today_completed"] == 3
    assert p3_3["daily_progress_pct"] == 100
    assert p3_3["daily_progress_pct_display"] == "100%"
    assert p3_3["is_today_goal_completed"] is True
    assert p3_3["date_details"][p3_3["today_iso"]]["is_goal_completed"] is True

    # 3. Change target -> 5 tasks/day (3 completed so far = 60%, tick removed until 5 reached)
    r5 = client.post(
        "/todos/progress/goal",
        json={"daily_goal": 5},
        headers={"X-Requested-With": "XMLHttpRequest"},
    ).get_json()["progress"]
    assert r5["daily_goal"] == 5
    assert r5["today_completed"] == 3
    assert r5["today_remaining"] == 2
    assert r5["daily_progress_pct"] == 60
    assert r5["daily_progress_pct_display"] == "60%"
    assert r5["is_today_goal_completed"] is False

    # Complete 4th and 5th -> 100% + tick returns
    client.post(f"/todos/{task_ids[3]}/toggle")
    client.post(f"/todos/{task_ids[4]}/toggle")
    p5_done = client.get("/todos/api/progress").get_json()["progress"]
    assert p5_done["today_completed"] == 5
    assert p5_done["daily_progress_pct"] == 100
    assert p5_done["is_today_goal_completed"] is True

    # 4. Change target -> 10 tasks/day (5 completed = 50%), then complete remaining 5 -> 100%
    r10 = client.post(
        "/todos/progress/goal",
        json={"daily_goal": 10},
        headers={"X-Requested-With": "XMLHttpRequest"},
    ).get_json()["progress"]
    assert r10["daily_goal"] == 10
    assert r10["today_completed"] == 5
    assert r10["today_remaining"] == 5
    assert r10["daily_progress_pct"] == 50
    assert r10["is_today_goal_completed"] is False

    for tid in task_ids[5:]:
        client.post(f"/todos/{tid}/toggle")

    p10_done = client.get("/todos/api/progress").get_json()["progress"]
    assert p10_done["today_completed"] == 10
    assert p10_done["daily_progress_pct"] == 100
    assert p10_done["is_today_goal_completed"] is True

    # 5. Logout and log back in -> saved goal=10 & progress persist cleanly
    client.get("/auth/logout", follow_redirects=True)
    client.post(
        "/auth/login",
        data={"email": "todo.student@gurugramuniv.ac.in", "password": "SecurePass123!"},
        follow_redirects=True,
    )
    relogin_html = client.get("/todos/progress").get_data(as_text=True)
    assert "10 Tasks Per Day" in relogin_html
    assert "10/10" in relogin_html
    assert "goal-modal-backdrop is-open" not in relogin_html

    # 6. Also verify targets 1 and 2 via custom input endpoint
    for tgt in (2, 1):
        res_tgt = client.post(
            "/todos/progress/goal",
            json={"daily_goal": tgt},
            headers={"X-Requested-With": "XMLHttpRequest"},
        ).get_json()
        assert res_tgt["daily_goal"] == tgt
        assert res_tgt["progress"]["today_completed"] == 10
        assert res_tgt["progress"]["daily_progress_pct"] == 100
        assert res_tgt["progress"]["is_today_goal_completed"] is True


def test_leetcode_daily_goal_workflow_and_rules_1_to_6(client, auth_student, app):
    """
    Verifies full workflow & Rules 1-6:
    - First-time daily goal selection persists in DB and stops re-prompting
    - 1st task -> 1/2 (50%), 2nd task -> 2/2 (100%) + Daily Goal Completed! + calendar tick
    - Toggle done -> pending -> done never double-counts; undo removes green tick
    - Completing > goal (3/2) shows 3/2 and caps visual progress at 100%
    - Change Daily Goal updates today's target immediately
    """
    # 1. Save daily goal = 2 tasks/day
    goal_resp = client.post(
        "/todos/progress/goal",
        json={"daily_goal": 2},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert goal_resp.status_code == 200
    g_data = goal_resp.get_json()
    assert g_data["success"] is True
    assert g_data["daily_goal"] == 2
    assert g_data["progress"]["needs_goal_setup"] is False
    assert g_data["progress"]["today_completed"] == 0
    assert g_data["progress"]["today_remaining"] == 2
    assert g_data["progress"]["daily_progress_pct"] == 0

    # Re-opening /todos/progress does not force setup modal open
    page_after_goal = client.get("/todos/progress")
    assert page_after_goal.status_code == 200
    assert b"goal-modal-backdrop is-open" not in page_after_goal.data
    assert b"2 Tasks Per Day" in page_after_goal.data

    # 2. Create 3 academic tasks via To-Do List
    for title in [
        "Complete DBMS assignment",
        "Practice Python programming",
        "Solve DSA questions",
    ]:
        client.post(
            "/todos/add",
            data={"title": title, "category": "Study", "priority": "Medium"},
            follow_redirects=True,
        )

    with app.app_context():
        tasks = TodoTask.query.filter_by(user_id=auth_student.id).order_by(TodoTask.id.asc()).all()
        assert len(tasks) == 3
        tid1, tid2, tid3 = [t.id for t in tasks]

    # Pending tasks do not count (Rule 1)
    p0 = client.get("/todos/api/progress").get_json()["progress"]
    assert p0["today_completed"] == 0
    assert p0["is_today_goal_completed"] is False

    # Complete task 1 -> 1/2 (50%), remaining 1, no green checkmark yet
    client.post(f"/todos/{tid1}/toggle")
    p1 = client.get("/todos/api/progress").get_json()["progress"]
    assert p1["today_completed"] == 1
    assert p1["today_remaining"] == 1
    assert p1["daily_progress_pct"] == 50
    assert p1["is_today_goal_completed"] is False
    today_cell_1 = p1["date_details"][p1["today_iso"]]
    assert today_cell_1["is_goal_completed"] is False
    assert [t["title"] for t in today_cell_1["completed_tasks"]] == ["Complete DBMS assignment"]

    # Toggle task 1 back to pending and completed again -> STILL 1/2, never 2/2 (Rules 2 & 3)
    client.post(f"/todos/{tid1}/toggle")
    client.post(f"/todos/{tid1}/toggle")
    p1_re = client.get("/todos/api/progress").get_json()["progress"]
    assert p1_re["today_completed"] == 1
    assert p1_re["daily_progress_pct"] == 50
    assert p1_re["is_today_goal_completed"] is False

    # Complete task 2 -> 2/2 (100%), Daily Goal Completed! + green checkmark on calendar date
    client.post(f"/todos/{tid2}/toggle")
    p2 = client.get("/todos/api/progress").get_json()["progress"]
    assert p2["today_completed"] == 2
    assert p2["today_remaining"] == 0
    assert p2["daily_progress_pct"] == 100
    assert p2["is_today_goal_completed"] is True
    assert p2["current_streak"] >= 1
    assert p2["date_details"][p2["today_iso"]]["is_goal_completed"] is True
    assert len(p2["date_details"][p2["today_iso"]]["completed_tasks"]) == 2

    # Progress HTML renders celebration pill & checkmark circle
    html2 = client.get("/todos/progress").get_data(as_text=True)
    assert "Daily Goal Completed!" in html2
    assert "lc-check-circle" in html2

    # Rule 6: Complete task 3 -> 3/2, remaining 0, progress capped cleanly at 100%
    client.post(f"/todos/{tid3}/toggle")
    p3 = client.get("/todos/api/progress").get_json()["progress"]
    assert p3["today_completed"] == 3
    assert p3["today_remaining"] == 0
    assert p3["daily_progress_pct"] == 100
    assert p3["is_today_goal_completed"] is True

    # Rules 4 & 5: Undo task 3 and task 2 -> drops to 1/2 (50%), green tick removed!
    client.post(f"/todos/{tid3}/toggle")
    client.post(f"/todos/{tid2}/toggle")
    p_undone = client.get("/todos/api/progress").get_json()["progress"]
    assert p_undone["today_completed"] == 1
    assert p_undone["today_remaining"] == 1
    assert p_undone["daily_progress_pct"] == 50
    assert p_undone["is_today_goal_completed"] is False
    assert p_undone["date_details"][p_undone["today_iso"]]["is_goal_completed"] is False

    # Change daily goal to 1 task/day -> today's 1 task now achieves 1/1 (100%)
    change_resp = client.post(
        "/todos/progress/goal",
        json={"daily_goal": 1},
        headers={"X-Requested-With": "XMLHttpRequest"},
    ).get_json()
    assert change_resp["daily_goal"] == 1
    assert change_resp["progress"]["today_completed"] == 1
    assert change_resp["progress"]["daily_progress_pct"] == 100
    assert change_resp["progress"]["is_today_goal_completed"] is True


def test_historical_streaks_and_calendar_month_navigation(client, auth_student, app):
    """Verify historical completions across dates preserve streaks and calendar month navigation."""
    client.post("/todos/progress/goal", json={"daily_goal": 1}, headers={"X-Requested-With": "XMLHttpRequest"})

    today = date.today()
    yesterday = today - timedelta(days=1)
    two_days_ago = today - timedelta(days=2)

    with app.app_context():
        for d, title in [
            (two_days_ago, "Revise Linear Algebra"),
            (yesterday, "Finish OS Assignment"),
            (today, "Solve 5 LeetCode Mediums"),
        ]:
            t = TodoTask(user_id=auth_student.id, title=title, category="Study", priority="Medium")
            t.mark_completed(d)
            db.session.add(t)
        db.session.commit()

    api_data = client.get(f"/todos/api/progress?year={today.year}&month={today.month}").get_json()["progress"]
    assert api_data["current_streak"] == 3
    assert api_data["longest_streak"] == 3
    assert api_data["total_active_days"] == 3
    assert api_data["total_completed_tasks"] == 3
    assert api_data["date_details"][yesterday.isoformat()]["is_goal_completed"] is True
    assert api_data["date_details"][yesterday.isoformat()]["completed_tasks"][0]["title"] == "Finish OS Assignment"

    # Navigate to previous month cleanly
    prev_y = api_data["calendar"]["prev_year"]
    prev_m = api_data["calendar"]["prev_month"]
    prev_resp = client.get(f"/todos/api/progress?year={prev_y}&month={prev_m}").get_json()
    assert prev_resp["success"] is True
    assert prev_resp["progress"]["calendar"]["year"] == prev_y
    assert prev_resp["progress"]["calendar"]["month"] == prev_m


def test_independent_achievements_only_qualifying_tasks_advance(client, auth_student, app):
    """
    Verifies that every achievement tracks its own progress independently.
    Completing 2 normal (Medium/Low) tasks sequentially allocates task 1 to Task Novice
    and task 2 to Consistent Scholar (1/5), while Productivity Master is locked (0/10),
    and Priority Champion remains at 0/3 (not 2/3).
    """
    with app.app_context():
        t1 = TodoTask(user_id=auth_student.id, title="Assignment 1", category="Assignment", priority="Medium", points=15)
        t2 = TodoTask(user_id=auth_student.id, title="Study Session", category="Study", priority="Low", points=10)
        t3 = TodoTask(user_id=auth_student.id, title="Final Exam Prep", category="Exam Prep", priority="High", points=20)
        db.session.add_all([t1, t2, t3])
        db.session.commit()
        t1_id, t2_id, t3_id = t1.id, t2.id, t3.id

    # 1. Complete task 1 (Medium)
    client.post(f"/todos/{t1_id}/toggle")

    from app.services.reward_service import get_rewards_dashboard_data

    with app.app_context():
        d1 = get_rewards_dashboard_data(auth_student.id)
        bm1 = {b["id"]: b for b in d1["badges"]}
        # Task Novice is unlocked (1/1)
        assert bm1["task_novice"]["unlocked"] is True
        assert bm1["task_novice"]["progress"] == "1/1 tasks"
        # Consistent Scholar is 0/5
        assert bm1["consistent_scholar"]["unlocked"] is False
        assert bm1["consistent_scholar"]["progress"] == "0/5 tasks"
        # Productivity Master is locked 0/10
        assert bm1["productivity_master"]["unlocked"] is False
        assert bm1["productivity_master"]["status"] == "locked"
        # Priority Champion is 0/3
        assert bm1["high_priority_champion"]["progress"] == "0/3 high-priority"

    # 2. Complete task 2 (Low)
    client.post(f"/todos/{t2_id}/toggle")

    with app.app_context():
        d2 = get_rewards_dashboard_data(auth_student.id)
        bm2 = {b["id"]: b for b in d2["badges"]}
        # Task Novice remains permanently unlocked at 1/1
        assert bm2["task_novice"]["unlocked"] is True
        assert bm2["task_novice"]["progress"] == "1/1 tasks"
        # Consistent Scholar now has 1/5 tasks (20%)
        assert bm2["consistent_scholar"]["unlocked"] is False
        assert bm2["consistent_scholar"]["progress"] == "1/5 tasks"
        assert bm2["consistent_scholar"]["progress_pct"] == 20.0
        # Productivity Master is still locked at 0/10
        assert bm2["productivity_master"]["unlocked"] is False
        assert bm2["productivity_master"]["progress"] == "0/10 tasks"
        # Priority Champion MUST still be 0/3 (0%) because neither task was High priority!
        assert bm2["high_priority_champion"]["progress"] == "0/3 high-priority"

    # 3. Now complete High priority task (t3)
    client.post(f"/todos/{t3_id}/toggle")

    with app.app_context():
        d3 = get_rewards_dashboard_data(auth_student.id)
        bm3 = {b["id"]: b for b in d3["badges"]}
        # Consistent Scholar advances to 2/5 (40%)
        assert bm3["consistent_scholar"]["progress"] == "2/5 tasks"
        assert bm3["consistent_scholar"]["progress_pct"] == 40.0
        # Priority Champion advances to 1/3 (33.3%)
        assert bm3["high_priority_champion"]["progress"] == "1/3 high-priority"
        assert bm3["high_priority_champion"]["progress_pct"] == 33.3


def test_sequential_independent_badge_tracking_user_exact_example(client, auth_student, app):
    """
    Verifies the user's exact 7-task sequential milestone table:
    | Action           | Task Novice    | Consistent Scholar | Productivity Master |
    | Complete task 1  | Unlocked 1/1   | 0/5                | Locked 0/10         |
    | Complete task 2  | 1/1            | 1/5                | 0/10 (Locked)       |
    | Complete task 3  | 1/1            | 2/5                | 0/10 (Locked)       |
    | Complete task 4  | 1/1            | 3/5                | 0/10 (Locked)       |
    | Complete task 5  | 1/1            | 4/5                | 0/10 (Locked)       |
    | Complete task 6  | 1/1            | Unlocked 5/5       | 0/10 (Active)       |
    | Complete task 7  | 1/1            | 5/5                | 1/10                |
    """
    task_ids = []
    with app.app_context():
        for i in range(1, 8):
            t = TodoTask(user_id=auth_student.id, title=f"Sequential Task {i}", category="Assignment", priority="Medium", points=10)
            db.session.add(t)
            db.session.flush()
            task_ids.append(t.id)
        db.session.commit()

    from app.services.reward_service import get_rewards_dashboard_data

    # Task 1
    client.post(f"/todos/{task_ids[0]}/toggle")
    with app.app_context():
        b = {x["id"]: x for x in get_rewards_dashboard_data(auth_student.id)["badges"]}
        assert b["task_novice"]["unlocked"] is True
        assert b["task_novice"]["progress"] == "1/1 tasks"
        assert b["consistent_scholar"]["unlocked"] is False
        assert b["consistent_scholar"]["progress"] == "0/5 tasks"
        assert b["productivity_master"]["unlocked"] is False
        assert b["productivity_master"]["status"] == "locked"
        assert b["productivity_master"]["progress"] == "0/10 tasks"

    # Task 2
    client.post(f"/todos/{task_ids[1]}/toggle")
    with app.app_context():
        b = {x["id"]: x for x in get_rewards_dashboard_data(auth_student.id)["badges"]}
        assert b["task_novice"]["unlocked"] is True
        assert b["task_novice"]["progress"] == "1/1 tasks"
        assert b["consistent_scholar"]["unlocked"] is False
        assert b["consistent_scholar"]["progress"] == "1/5 tasks"
        assert b["productivity_master"]["status"] == "locked"
        assert b["productivity_master"]["progress"] == "0/10 tasks"

    # Task 3
    client.post(f"/todos/{task_ids[2]}/toggle")
    with app.app_context():
        b = {x["id"]: x for x in get_rewards_dashboard_data(auth_student.id)["badges"]}
        assert b["consistent_scholar"]["progress"] == "2/5 tasks"
        assert b["productivity_master"]["progress"] == "0/10 tasks"

    # Task 4
    client.post(f"/todos/{task_ids[3]}/toggle")
    with app.app_context():
        b = {x["id"]: x for x in get_rewards_dashboard_data(auth_student.id)["badges"]}
        assert b["consistent_scholar"]["progress"] == "3/5 tasks"
        assert b["productivity_master"]["progress"] == "0/10 tasks"

    # Task 5
    client.post(f"/todos/{task_ids[4]}/toggle")
    with app.app_context():
        b = {x["id"]: x for x in get_rewards_dashboard_data(auth_student.id)["badges"]}
        assert b["consistent_scholar"]["progress"] == "4/5 tasks"
        assert b["productivity_master"]["progress"] == "0/10 tasks"

    # Task 6
    client.post(f"/todos/{task_ids[5]}/toggle")
    with app.app_context():
        b = {x["id"]: x for x in get_rewards_dashboard_data(auth_student.id)["badges"]}
        assert b["consistent_scholar"]["unlocked"] is True
        assert b["consistent_scholar"]["progress"] == "5/5 tasks"
        assert b["productivity_master"]["unlocked"] is False
        assert b["productivity_master"]["status"] == "active"
        assert b["productivity_master"]["progress"] == "0/10 tasks"

    # Task 7
    client.post(f"/todos/{task_ids[6]}/toggle")
    with app.app_context():
        b = {x["id"]: x for x in get_rewards_dashboard_data(auth_student.id)["badges"]}
        assert b["task_novice"]["unlocked"] is True
        assert b["task_novice"]["progress"] == "1/1 tasks"
        assert b["consistent_scholar"]["unlocked"] is True
        assert b["consistent_scholar"]["progress"] == "5/5 tasks"
        assert b["productivity_master"]["unlocked"] is False
        assert b["productivity_master"]["progress"] == "1/10 tasks"
        assert b["productivity_master"]["progress_pct"] == 10.0

        # Verify Priority Champion remained 0/3 because all tasks were Medium priority
        assert b["high_priority_champion"]["progress"] == "0/3 high-priority"

    # Verify persistent state upon page refresh
    res = client.get("/todos/progress")
    assert res.status_code == 200
    assert b"Total Completed" in res.data
    assert b"Sequential Task 7" in res.data



def test_repeatable_milestones_continuous_cycle_and_reset(client, auth_student, app):
    """
    Verifies repeatable 5-task milestones:
    - Complete 5 tasks -> Milestone 1 unlocks with +50 points.
    - Counter resets to 0 for Milestone 2.
    - Lifetime tasks completed remains 5 (not reset).
    - Complete 5 more tasks -> Milestone 2 unlocks with +50 points.
    - Counter resets to 0 for Milestone 3.
    """
    task_ids = []
    with app.app_context():
        for i in range(1, 11):
            t = TodoTask(user_id=auth_student.id, title=f"Milestone Task {i}", category="Assignment", priority="Medium", points=10)
            db.session.add(t)
            db.session.flush()
            task_ids.append(t.id)
        db.session.commit()

    from app.services.reward_service import get_rewards_dashboard_data

    # Complete first 5 tasks
    for tid in task_ids[:5]:
        res = client.post(f"/todos/{tid}/toggle")
        assert res.status_code == 302 or res.status_code == 200

    with app.app_context():
        data1 = get_rewards_dashboard_data(auth_student.id)
        # Milestone 1 should be completed
        assert data1["milestones_completed"] == 1
        # Active cycle counter resets to 0 for Milestone 2
        assert data1["current_cycle_tasks"] == 0
        # Bonus points earned from milestone = 50
        assert data1["milestone_bonus_points"] == 50
        # Lifetime completed tasks count is preserved (5 tasks)
        assert data1["completed_count"] == 5

        # Check milestones display structure
        active_m = [m for m in data1["milestones_display"] if m["is_active"]][0]
        assert active_m["title"] == "Milestone 2"
        assert active_m["tasks_completed"] == 0
        assert active_m["tasks_target"] == 5

    # Complete next 5 tasks (6 to 10)
    for tid in task_ids[5:]:
        client.post(f"/todos/{tid}/toggle")

    with app.app_context():
        data2 = get_rewards_dashboard_data(auth_student.id)
        # Milestone 2 should now be completed (2 total milestones cleared)
        assert data2["milestones_completed"] == 2
        # Active cycle counter resets to 0 for Milestone 3
        assert data2["current_cycle_tasks"] == 0
        # Total bonus points = 100
        assert data2["milestone_bonus_points"] == 100
        # Lifetime completed count = 10
        assert data2["completed_count"] == 10


def test_anti_duplicate_reward_claims_on_toggle_and_delete(client, auth_student, app):
    """
    Verifies that toggling a task to pending and re-completing it does NOT award
    duplicate milestone progress or duplicate rewards.
    """
    with app.app_context():
        t = TodoTask(user_id=auth_student.id, title="Single Task", category="Assignment", priority="Medium", points=15)
        db.session.add(t)
        db.session.commit()
        t_id = t.id

    from app.services.reward_service import get_rewards_dashboard_data

    # 1. Complete task
    client.post(f"/todos/{t_id}/toggle")
    with app.app_context():
        d1 = get_rewards_dashboard_data(auth_student.id)
        assert d1["current_cycle_tasks"] == 1

    # 2. Mark pending
    client.post(f"/todos/{t_id}/toggle")
    with app.app_context():
        d2 = get_rewards_dashboard_data(auth_student.id)
        # Task is pending, but cycle count does not duplicate
        assert d2["completed_count"] == 0

    # 3. Mark complete again
    client.post(f"/todos/{t_id}/toggle")
    with app.app_context():
        d3 = get_rewards_dashboard_data(auth_student.id)
        # current_cycle_tasks should still be 1 (not 2!)
        assert d3["current_cycle_tasks"] == 1
        assert d3["completed_count"] == 1



def test_todos_user_isolation(client, auth_student, app):
    """Student cannot toggle or delete another student's task."""
    with app.app_context():
        other_user = User(email="other.student@gurugramuniv.ac.in", full_name="Other Student")
        other_user.set_password("OtherPass123!")
        db.session.add(other_user)
        db.session.commit()

        other_task = TodoTask(
            user_id=other_user.id,
            title="Private Other Task",
            category="Assignment",
        )
        db.session.add(other_task)
        db.session.commit()
        other_task_id = other_task.id

    # Try toggle from auth_student
    res_toggle = client.post(f"/todos/{other_task_id}/toggle")
    assert res_toggle.status_code == 404

    # Try delete from auth_student
    res_delete = client.post(f"/todos/{other_task_id}/delete")
    assert res_delete.status_code == 404

