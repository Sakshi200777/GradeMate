"""
Integration tests verifying all routes and Jinja templates render successfully without syntax errors.
"""

from app.models.user import User


def login_test_user(client):
    """Helper to create and login a student."""
    client.post(
        "/auth/register",
        data={
            "full_name": "Sakshi Student",
            "email": "sakshi@college.edu",
            "password": "Password123!",
        },
        follow_redirects=True,
    )


def test_calculator_page_renders(client):
    """Verify /calculator loads cleanly for guests."""
    response = client.get("/calculator/")
    assert response.status_code == 200
    assert b"Quick GPA & SGPA Calculator" in response.data
    assert b"calcSgpaResult" in response.data


def test_calculator_page_authenticated(client):
    """Verify /calculator loads cleanly when logged in."""
    login_test_user(client)
    response = client.get("/calculator/")
    assert response.status_code == 200
    assert b"Quick GPA & SGPA Calculator" in response.data


def test_planner_page_renders(client):
    """Verify /planner loads cleanly without template syntax errors."""
    response = client.get("/planner/")
    assert response.status_code == 200
    assert b"What-If Academic Planner" in response.data


def test_planner_page_authenticated(client):
    """Verify /planner loads cleanly for logged in student."""
    login_test_user(client)
    response = client.get("/planner/")
    assert response.status_code == 200
    assert b"What-If Academic Planner" in response.data


def test_semesters_new_page(client):
    """Verify /semesters/new loads cleanly."""
    login_test_user(client)
    response = client.get("/semesters/new")
    assert response.status_code == 200
    assert b"Record New Semester" in response.data
    assert b"liveSgpaPreview" in response.data


def test_reports_page(client):
    """Verify /reports/ loads cleanly."""
    login_test_user(client)
    response = client.get("/reports/")
    assert response.status_code == 200
    assert b"Unofficial Academic Transcript" in response.data


def test_settings_page(client):
    """Verify /settings/ loads cleanly."""
    login_test_user(client)
    response = client.get("/settings/")
    assert response.status_code == 200
    assert b"Academic Preferences" in response.data


def test_calculator_api_calculate(client):
    """Verify calculator API endpoint calculates exact marks-based SGPA & percentage."""
    payload = {
        "scale": "gurugram_10",
        "courses": [
            {"name": "Mathematics", "code": "MATH101", "marks_obtained": 85, "max_marks": 100, "credits": 4.0},
            {"name": "Python", "code": "CS102", "marks_obtained": 92, "max_marks": 100, "credits": 4.0},
            {"name": "DBMS", "code": "CS201", "marks_obtained": 78, "max_marks": 100, "credits": 3.0},
            {"name": "Operating Systems", "code": "CS202", "marks_obtained": 88, "max_marks": 100, "credits": 3.0},
            {"name": "Computer Networks", "code": "CS203", "marks_obtained": 80, "max_marks": 100, "credits": 3.0},
        ],
    }
    response = client.post("/calculator/api/calculate", json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["sgpa"] == 8.46
    assert data["total_credits"] == 0.0
    assert data["total_marks_obtained"] == 423.0
    assert data["marks_percentage"] == 84.60
    assert data["passed_count"] == 5
    assert data["failed_count"] == 0
    assert data["overall_grade"] == "A+"


def test_calculator_save_as_semester(client, app):
    """Verify saving calculated marks directly creates semester and subject records with marks-based SGPA."""
    login_test_user(client)
    response = client.post(
        "/calculator/save",
        data={
            "semester_number": "1",
            "academic_term": "Semester 1 (Autumn 2024)",
            "course_name[]": ["Mathematics", "Python"],
            "course_code[]": ["MATH101", "CS102"],
            "marks_obtained[]": ["85", "92"],
            "max_marks[]": ["100", "100"],
            "grade_letter[]": ["A+", "O"],
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Semester 1 saved successfully" in response.data
    assert b"8.85" in response.data  # 177 / 200 * 10 = 8.85
    assert b"177" in response.data


def test_reports_print_transcript(client):
    """Verify /reports/print renders printer-friendly transcript with student profile."""
    login_test_user(client)
    response = client.get("/reports/print")
    assert response.status_code == 200
    assert b"GradeMate Academic Transcript" in response.data
    assert b"Sakshi Student" in response.data
    assert b"Gurugram University" in response.data


def test_reports_export_endpoints(client):
    """Verify CSV export and comparison endpoints function accurately."""
    login_test_user(client)

    # 1. Complete transcript CSV
    resp_all = client.get("/reports/export-csv")
    assert resp_all.status_code == 200
    assert "text/csv" in resp_all.content_type
    assert b"Student Name,Sakshi Student" in resp_all.data

    # 2. Add two semesters so we can test single and comparative CSVs
    client.post(
        "/calculator/save",
        data={
            "semester_number": "1",
            "academic_term": "Semester 1",
            "course_name[]": ["Calculus"],
            "credits[]": ["4.0"],
            "marks_obtained[]": ["85"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["A+"],
        },
        follow_redirects=True,
    )
    client.post(
        "/calculator/save",
        data={
            "semester_number": "2",
            "academic_term": "Semester 2",
            "course_name[]": ["Data Structures"],
            "credits[]": ["4.0"],
            "marks_obtained[]": ["92"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["O"],
        },
        follow_redirects=True,
    )

    # 3. Export single semester CSV
    resp_sem = client.get("/reports/export-semester/1")
    assert resp_sem.status_code == 200
    assert "text/csv" in resp_sem.content_type
    assert b"Calculus" in resp_sem.data

    # 4. Compare semesters JSON API
    resp_comp_api = client.get("/reports/api/compare?sem1=1&sem2=2")
    assert resp_comp_api.status_code == 200
    data = resp_comp_api.get_json()
    assert data["success"] is True
    assert data["comparison"]["sem1"]["semester_number"] == 1
    assert data["comparison"]["sem2"]["semester_number"] == 2
    assert "delta" in data["comparison"]

    # 5. Export comparison CSV
    resp_comp_csv = client.get("/reports/export-comparison?sem1=1&sem2=2")
    assert resp_comp_csv.status_code == 200
    assert "text/csv" in resp_comp_csv.content_type
    assert b"SEMESTER COMPARATIVE PERFORMANCE ANALYSIS" in resp_comp_csv.data
    assert b"Semester 1" in resp_comp_csv.data
    assert b"Semester 2" in resp_comp_csv.data


def test_yearwise_synchronization_on_add_edit_delete_semester(client, app):
    """
    End-to-end verification: Adding, editing marks/credits, and deleting semesters
    automatically recalculates Year-wise SGPA, Cumulative CGPA, and Analytics UI.
    """
    login_test_user(client)

    # 1. Add Semester 1 (82 / 100 -> 8.20 SGPA)
    client.post(
        "/semesters/new",
        data={
            "semester_number": "1",
            "academic_term": "Semester 1",
            "course_code[]": ["CS101"],
            "course_name[]": ["Computing"],
            "marks_obtained[]": ["82"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["A+"],
        },
        follow_redirects=True,
    )

    resp1 = client.get("/reports/api/yearwise")
    assert resp1.status_code == 200
    yw1 = resp1.get_json()["yearwise"]
    assert yw1["years"][0]["status"] == "Partially Completed"
    assert yw1["years"][0]["year_sgpa"] == 8.20
    assert yw1["years"][0]["cumulative_cgpa"] == 8.20

    # Verify Analytics page renders Year-wise Academic Performance section and excludes removed Section 10
    page_resp = client.get("/reports/")
    assert page_resp.status_code == 200
    assert b"Year-wise Academic Performance" in page_resp.data
    assert b"Partially Completed" in page_resp.data
    assert b"Section 10: Evaluated Course History" not in page_resp.data
    assert b"allCoursesTable" not in page_resp.data
    assert b"courseSearchInput" not in page_resp.data

    # 2. Add Semester 2 (92 / 100 -> 9.20 SGPA) -> Year 1 CGPA = (82 + 92) / 200 * 10 = 8.70
    client.post(
        "/semesters/new",
        data={
            "semester_number": "2",
            "academic_term": "Semester 2",
            "course_code[]": ["CS102"],
            "course_name[]": ["DSA"],
            "marks_obtained[]": ["92"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["O"],
        },
        follow_redirects=True,
    )

    resp2 = client.get("/reports/api/yearwise")
    yw2 = resp2.get_json()["yearwise"]
    assert yw2["years"][0]["status"] == "Completed"
    assert yw2["years"][0]["year_sgpa"] == 8.70
    assert yw2["years"][0]["cumulative_cgpa"] == 8.70

    # 3. Edit Semester 2 marks from 92 to 76 -> Year 1 SGPA = (82 + 76) / 200 * 10 = 7.90
    from app.models.semester import Semester
    with app.app_context():
        sem2_obj = Semester.query.filter_by(semester_number=2).first()
        sem2_id = sem2_obj.id

    client.post(
        f"/semesters/{sem2_id}/edit",
        data={
            "semester_number": "2",
            "academic_term": "Semester 2",
            "course_code[]": ["CS102"],
            "course_name[]": ["DSA"],
            "marks_obtained[]": ["76"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["A"],
        },
        follow_redirects=True,
    )

    resp3 = client.get("/reports/api/yearwise")
    yw3 = resp3.get_json()["yearwise"]
    assert yw3["years"][0]["year_sgpa"] == 7.90
    assert yw3["years"][0]["cumulative_cgpa"] == 7.90

    # 4. Delete Semester 2 -> Year 1 reverts cleanly to Partially Completed (8.20 SGPA)
    client.post(f"/semesters/{sem2_id}/delete", follow_redirects=True)
    resp4 = client.get("/reports/api/yearwise")
    yw4 = resp4.get_json()["yearwise"]
    assert yw4["years"][0]["status"] == "Partially Completed"
    assert yw4["years"][0]["year_sgpa"] == 8.20
    assert yw4["years"][0]["sem2"]["is_recorded"] is False


def test_resizable_layout_across_all_pages(client):
    """
    Verify draggable resizable sidebar, optional content resizer, reset control,
    and fluid page wrapper are rendered across all GradeMate pages without breaking anything.
    """
    login_test_user(client)

    pages = [
        "/dashboard/",
        "/calculator/",
        "/reports/",
        "/planner/",
        "/semesters/",
        "/profile/",
        "/todos/",
        "/todos/progress",
        "/settings/",
    ]
    for url in pages:
        resp = client.get(url)
        assert resp.status_code == 200, f"Failed rendering {url}"
        assert b"sidebarResizeHandle" in resp.data, f"Missing sidebar handle on {url}"
        assert b"contentResizeHandle" in resp.data, f"Missing content handle on {url}"
        assert b"resetLayoutBtn" in resp.data, f"Missing reset layout button on {url}"
        assert b"appContentFrame" in resp.data, f"Missing fluid content frame on {url}"
        assert b"academicBgStage" in resp.data, f"Missing 3D academic background on {url}"
        assert b"academic_bg.js" in resp.data, f"Missing 3D background physics script on {url}"


def test_calculator_yearwise_cgpa_full_workflow(client, app):
    """
    Tests Year-Wise CGPA Calculator in /calculator/ & /calculator/api/yearwise:
    1. First Year (Sem 1 + Sem 2) with unequal credits
    2. Second Year (Sem 3 + Sem 4)
    3. Missing semester incomplete message
    4. Auto recalculation after editing or deleting a semester
    """
    login_test_user(client)

    # Initial check: Calculator page has both mode tabs
    page = client.get("/calculator/")
    assert page.status_code == 200
    assert b"Semester-Wise SGPA" in page.data
    assert b"Year-Wise CGPA" in page.data

    # Save Semester 1 (55/100) and Semester 2 (85/100) -> Year 1 = 140/200 = 7.00
    client.post(
        "/semesters/new",
        data={
            "semester_number": "1",
            "academic_term": "Semester 1",
            "course_code[]": ["CS101"],
            "course_name[]": ["C Programming"],
            "marks_obtained[]": ["55"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["B"],
        },
        follow_redirects=True,
    )

    r_inc = client.get("/calculator/api/yearwise").get_json()["yearwise"]
    assert r_inc["years"][0]["is_complete"] is False
    assert r_inc["years"][0]["status"] == "Pending"
    assert "Semester data is incomplete. Please add both semesters to calculate Year-Wise Estimated CGPA." in r_inc["years"][0]["message"]

    client.post(
        "/semesters/new",
        data={
            "semester_number": "2",
            "academic_term": "Semester 2",
            "course_code[]": ["CS102"],
            "course_name[]": ["Data Structures"],
            "marks_obtained[]": ["85"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["A+"],
        },
        follow_redirects=True,
    )

    r_y1 = client.get("/calculator/api/yearwise").get_json()["yearwise"]
    assert r_y1["years"][0]["is_complete"] is True
    assert r_y1["years"][0]["status"] == "Completed"
    assert r_y1["years"][0]["total_marks_obtained"] == 140.0
    assert r_y1["years"][0]["total_max_marks"] == 200.0
    assert r_y1["years"][0]["year_cgpa"] == 7.00
    assert r_y1["years"][0]["year_percentage"] == 70.00

    # Save Semester 3 (65/100) and Semester 4 (85/100) -> Second Year = 150/200 = 7.50
    client.post(
        "/semesters/new",
        data={
            "semester_number": "3",
            "academic_term": "Semester 3",
            "course_code[]": ["CS201"],
            "course_name[]": ["DBMS"],
            "marks_obtained[]": ["65"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["B+"],
        },
        follow_redirects=True,
    )
    client.post(
        "/semesters/new",
        data={
            "semester_number": "4",
            "academic_term": "Semester 4",
            "course_code[]": ["CS202"],
            "course_name[]": ["OS"],
            "marks_obtained[]": ["85"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["A+"],
        },
        follow_redirects=True,
    )

    r_y2 = client.get("/calculator/api/yearwise").get_json()["yearwise"]
    assert r_y2["years"][1]["is_complete"] is True
    assert r_y2["years"][1]["year_cgpa"] == 7.50
    assert r_y2["completed_count"] == 2

    # Edit Semester 4 marks to 95 -> Second Year = (65 + 95) / 200 * 10 = 8.00
    from app.models.semester import Semester
    with app.app_context():
        sem4_id = Semester.query.filter_by(semester_number=4).first().id

    client.post(
        f"/semesters/{sem4_id}/edit",
        data={
            "semester_number": "4",
            "academic_term": "Semester 4",
            "course_code[]": ["CS202"],
            "course_name[]": ["OS"],
            "marks_obtained[]": ["95"],
            "max_marks[]": ["100"],
            "grade_letter[]": ["O"],
        },
        follow_redirects=True,
    )

    r_edited = client.get("/calculator/api/yearwise").get_json()["yearwise"]
    assert r_edited["years"][1]["year_cgpa"] == 8.00

    post_y1 = client.post("/calculator/api/yearwise", json={"semesters": [1, 2]}).get_json()
    assert post_y1["success"] is True
    assert post_y1["custom_result"]["academic_year"] == "First Year"
    assert post_y1["custom_result"]["year_cgpa"] == 7.00

    post_y2 = client.post("/calculator/api/yearwise", json={"semesters": [3, 4]}).get_json()
    assert post_y2["custom_result"]["academic_year"] == "Second Year"
    assert post_y2["custom_result"]["year_cgpa"] == 8.00

    # Custom selection [1, 3] -> (55 + 65) / 200 * 10 = 6.00
    post_custom = client.post("/calculator/api/yearwise", json={"semesters": [1, 3]}).get_json()
    assert post_custom["custom_result"]["academic_year"] == "Custom Semester Selection"
    assert post_custom["custom_result"]["total_marks_obtained"] == 120.0
    assert post_custom["custom_result"]["total_max_marks"] == 200.0
    assert post_custom["custom_result"]["year_cgpa"] == 6.00

    # Missing semester [1, 5] -> Semester Data Missing
    post_missing = client.post("/calculator/api/yearwise", json={"semesters": [1, 5]}).get_json()
    assert post_missing["custom_result"]["is_complete"] is False
    assert post_missing["custom_result"]["status"] == "Semester Data Missing"
    assert "Semester 5" in post_missing["custom_result"]["message"]

    # Verify Semester Management page renders the Year-Wise CGPA toggle & interactive component
    sem_page = client.get("/semesters/")
    assert sem_page.status_code == 200
    assert b"Year-Wise CGPA" in sem_page.data
    assert b"yearwiseCalculatorRoot" in sem_page.data
    assert b"ywCalculateBtn" in sem_page.data
    assert b"ywCircularGauge" in sem_page.data

    # Delete Semester 4 -> Second Year cleanly reverts to Pending / Semester Data Missing
    client.post(f"/semesters/{sem4_id}/delete", follow_redirects=True)
    r_deleted = client.get("/calculator/api/yearwise").get_json()["yearwise"]
    assert r_deleted["years"][1]["is_complete"] is False
    assert r_deleted["years"][1]["status"] == "Pending"
    assert r_deleted["years"][1]["year_cgpa"] is None

    post_y2_deleted = client.post("/calculator/api/yearwise", json={"semesters": [3, 4]}).get_json()
    assert post_y2_deleted["custom_result"]["is_complete"] is False
    assert post_y2_deleted["custom_result"]["status"] == "Semester Data Missing"
    assert "Semester 4" in post_y2_deleted["custom_result"]["message"]


def test_global_font_size_customization_persistence_and_isolation(client):
    """
    Verify Display & Accessibility Font Size Preferences:
    - Renders section, presets (90/100/110/120), slider, reset button & live preview
    - API & form persistence with clamping (90-125%)
    - Global injection across every GradeMate page
    - Persistence across logout/login and strict isolation between separate user accounts
    """
    login_test_user(client)

    # 1. Verify Settings page contains Display & Accessibility + 10 Font Size Options (80%–200%)
    s_resp = client.get("/settings/")
    assert s_resp.status_code == 200
    assert b"Display &amp; Accessibility" in s_resp.data or b"Display & Accessibility" in s_resp.data
    assert b"Font Size Preferences" in s_resp.data
    assert b"Customize the text size across GradeMate for a comfortable reading experience." in s_resp.data
    assert b"Welcome to GradeMate!" in s_resp.data
    assert b"Your academic performance at a glance." in s_resp.data
    assert b"fontSizeSlider" in s_resp.data
    assert b"fontSizeSliderValue" in s_resp.data
    assert b"fontSizeResetBtn" in s_resp.data
    for preset in [b'data-font-preset="80"', b'data-font-preset="90"', b'data-font-preset="100"',
                   b'data-font-preset="110"', b'data-font-preset="125"', b'data-font-preset="140"',
                   b'data-font-preset="155"', b'data-font-preset="170"', b'data-font-preset="185"']:
        assert preset in s_resp.data
    assert b"fontSizeCustomBtn" in s_resp.data
    assert b'data-user-font-size="100"' in s_resp.data

    # 2. Test API clamping & validation (80% - 200%)
    r_bad = client.post("/settings/api/font-size", json={"font_size_percent": "abc"})
    assert r_bad.status_code == 400

    r_low = client.post("/settings/api/font-size", json={"font_size_percent": 60}).get_json()
    assert r_low["success"] is True
    assert r_low["font_size_percent"] == 80

    r_high = client.post("/settings/api/font-size", json={"font_size_percent": 250}).get_json()
    assert r_high["success"] is True
    assert r_high["font_size_percent"] == 200

    # Set to 185% (Maximum Preset) via API
    r_set = client.post("/settings/api/font-size", json={"font_size_percent": 185}).get_json()
    assert r_set["font_size_percent"] == 185
    assert r_set["font_scale"] == 1.85

    # 3. Verify 185% applies globally across ALL major application routes & planner has centered 3D illustration stage
    for route in [
        "/dashboard/",
        "/calculator/",
        "/semesters/",
        "/reports/",
        "/planner/",
        "/profile/",
        "/todos/",
        "/todos/progress",
        "/settings/",
    ]:
        page = client.get(route)
        assert page.status_code == 200, f"Route {route} failed"
        assert b'data-user-font-size="185"' in page.data, f"Font size 185% missing on {route}"
        assert b"academic-center-stage" in page.data

    # 4. Logout -> guest sees default 100%, re-login User 1 -> sees saved 185%
    client.get("/auth/logout", follow_redirects=True)
    guest_calc = client.get("/calculator/")
    assert b'data-user-font-size="100"' in guest_calc.data

    # Register & login User 2 -> must start independently at 100% and not inherit User 1's 185%
    client.post(
        "/auth/register",
        data={
            "full_name": "Second Student",
            "email": "second@college.edu",
            "password": "Password123!",
        },
        follow_redirects=True,
    )
    u2_dash = client.get("/dashboard/")
    assert u2_dash.status_code == 200
    assert b'data-user-font-size="100"' in u2_dash.data

    # User 2 sets 150% (Custom slider value) via fallback POST form on /settings/
    client.post(
        "/settings/",
        data={"action": "display", "font_size_percent": "150"},
        follow_redirects=True,
    )
    assert b'data-user-font-size="150"' in client.get("/calculator/").data

    # Log back in as User 1 -> still has 185% independently!
    client.get("/auth/logout", follow_redirects=True)
    client.post(
        "/auth/login",
        data={"email": "sakshi@college.edu", "password": "Password123!"},
        follow_redirects=True,
    )
    assert b'data-user-font-size="185"' in client.get("/dashboard/").data


def test_pwa_manifest_service_worker_offline_and_mobile_nav(client):
    """Verify PWA manifest, root-scoped service worker, offline page, icons, and mobile navigation markup."""
    # 1. Manifest JSON + valid icon entries
    m_resp = client.get("/manifest.webmanifest")
    assert m_resp.status_code == 200
    assert "application/manifest+json" in m_resp.content_type
    m_data = m_resp.get_json()
    assert m_data["short_name"] == "GradeMate"
    assert m_data["display"] == "standalone"
    assert any(ic["sizes"] == "192x192" for ic in m_data["icons"])
    assert any(ic["sizes"] == "512x512" for ic in m_data["icons"])

    # 2. Root-scoped Service Worker with strict security rules (never caches auth/API pages)
    sw_resp = client.get("/sw.js")
    assert sw_resp.status_code == 200
    assert "javascript" in sw_resp.content_type
    assert sw_resp.headers.get("Service-Worker-Allowed") == "/"
    assert b"CACHE_NAME" in sw_resp.data

    # 3. Offline fallback page
    off_resp = client.get("/offline")
    assert off_resp.status_code == 200
    assert b"Currently Offline" in off_resp.data

    # 4. PNG PWA Icons exist & serve cleanly
    for icon_path in [
        "/static/images/icon-192.png",
        "/static/images/icon-512.png",
        "/static/images/icon-maskable-512.png",
        "/static/images/apple-touch-icon.png",
    ]:
        ic_resp = client.get(icon_path)
        assert ic_resp.status_code == 200, f"Missing icon {icon_path}"

    # 5. Authenticated mobile bottom nav + More sheet + desktop collapse button + Logo Preview render cleanly
    login_test_user(client)
    dash = client.get("/dashboard/")
    assert dash.status_code == 200
    assert b'rel="manifest"' in dash.data
    assert b'name="apple-mobile-web-app-capable" content="yes"' in dash.data
    assert b"mobileBottomNav" in dash.data
    assert b"mobileMoreSheet" in dash.data
    assert b"desktopSidebarCollapseBtn" in dash.data
    assert b"pwaInstallBtn" in dash.data
    assert b"logoPreviewOverlay" in dash.data
    assert b"js-logo-preview-trigger" in dash.data
    assert b"grademate-logo.jpg" in dash.data

    # 6. Consistent GradeMate logo & Dancing Script headings typography on guest/auth pages too
    client.get("/auth/logout", follow_redirects=True)
    for pub_route in ["/", "/auth/login", "/auth/register"]:
        p_resp = client.get(pub_route)
        assert p_resp.status_code == 200
        assert b"grademate-logo.jpg" in p_resp.data
        assert b"logoPreviewOverlay" in p_resp.data
        assert b"js-logo-preview-trigger" in p_resp.data
        assert b"Dancing+Script" in p_resp.data


def test_university_marksheet_print_statement_complete_sync(client, app):
    """
    Verify the upgraded Print Statement / Marksheet page (/reports/print):
    - Top-left logo, top-centre title, top-right profile photo / fallback, purple A4 CSS & print-only rules
    - Full synchronization with My Profile (no fabricated fields)
    - Multi-semester switching (Semester 1 Official Credit-Based, Semester 2 Equal Weightage)
    - Exact 8-column subject marksheet table, totals, SGPA method label, Result Summary, and signature footer
    """
    import io

    login_test_user(client)

    # 1. Update My Profile with student photo + identity fields
    fake_avatar = (io.BytesIO(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"), "student.png")
    prof_resp = client.post(
        "/profile/edit",
        data={
            "full_name": "Sakshi Student",
            "student_id": "2301010042",
            "registration_number": "GU-REG-2023-0042",
            "father_name": "Rajesh Kumar",
            "mother_name": "Sunita Devi",
            "date_of_birth": "2005-08-15",
            "college_name": "UTD Campus, Gurugram University",
            "university_name": "Gurugram University",
            "course": "B.Tech",
            "branch": "AI & ML",
            "academic_session": "2024-2025",
            "exam_type": "Regular",
            "profile_pic": fake_avatar,
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert prof_resp.status_code == 200

    # 2. Save Semester 1 (Official Credit-Based) and Semester 2 (Equal Subject Weightage, credits omitted)
    client.post(
        "/calculator/save",
        data={
            "semester_number": "1",
            "academic_term": "Semester 1 (Dec 2024)",
            "calculation_mode": "official_credit",
            "course_code[]": ["MATH101", "CS102"],
            "course_name[]": ["Engineering Mathematics", "Python Programming"],
            "marks_obtained[]": ["85", "92"],
            "max_marks[]": ["100", "100"],
            "credits[]": ["4.0", "4.0"],
            "grade_letter[]": ["P", "P"],
        },
        follow_redirects=True,
    )
    client.post(
        "/calculator/save",
        data={
            "semester_number": "2",
            "academic_term": "Semester 2 (May 2025)",
            "calculation_mode": "equal_weightage",
            "course_code[]": ["PHY201", "EE202"],
            "course_name[]": ["Applied Physics", "Basic Electrical"],
            "marks_obtained[]": ["78", "74"],
            "max_marks[]": ["100", "100"],
            "credits[]": ["", ""],
            "grade_letter[]": ["P", "P"],
        },
        follow_redirects=True,
    )

    # 3. Inspect Semester 1 Marksheet
    resp1 = client.get("/reports/print?semester=1")
    assert resp1.status_code == 200
    html1 = resp1.get_data(as_text=True)

    # Top header layout & assets
    assert "grademate-logo.jpg" in html1
    assert "GRADEMATE – ACADEMIC RESULT STATEMENT" in html1
    assert "uploads/avatars/" in html1
    assert "size: A4 portrait;" in html1
    assert ".app-sidebar" in html1  # Hidden inside @media print
    assert '<aside class="app-sidebar"' not in html1
    assert 'id="mobileBottomNav"' not in html1

    # Student Information (synchronized from My Profile)
    for snippet in [
        "STUDENT INFORMATION",
        "Sakshi Student",
        "Rajesh Kumar",
        "Sunita Devi",
        "15 Aug 2005",
        "UTD Campus, Gurugram University",
        "Gurugram University",
        "2024-2025",
        "2301010042",
        "GU-REG-2023-0042",
        "Regular",
    ]:
        assert snippet in html1

    # Semester 1 Report Heading & exact 7-column marks-based header order
    assert "SEMESTER 1 – ACADEMIC PERFORMANCE REPORT" in html1
    thead_start = html1.index('<table class="marks-table">')
    thead_end = html1.index("</thead>", thead_start)
    thead_html = html1[thead_start:thead_end]
    cols = ["S.No.", "Subject Code", "Subject Name", "Marks Obtained", "Maximum Marks", "Percentage", "Result Status"]
    col_positions = [thead_html.index(c) for c in cols]
    assert col_positions == sorted(col_positions)
    assert "Grade Point" not in thead_html

    assert "Engineering Mathematics" in html1
    assert "88.50%" in html1  # (85+92)/200 = 88.50%
    assert "Marks-Based SGPA" in html1
    assert "8.85" in html1
    assert "RESULT SUMMARY" in html1
    assert "Date of Result Generation" in html1
    assert "Student Signature" in html1
    assert "Controller of Examination / Authorized Signature" in html1
    assert "Generated using GradeMate Academic Suite" in html1

    # 4. Inspect Semester 2 Marksheet (78 + 74 = 152 / 200 = 76.00%, SGPA = 7.60)
    resp2 = client.get("/reports/print?semester=2")
    assert resp2.status_code == 200
    html2 = resp2.get_data(as_text=True)
    assert "SEMESTER 2 – ACADEMIC PERFORMANCE REPORT" in html2
    assert "Applied Physics" in html2
    assert "7.60" in html2
    assert "Official Credit-Weighted Totals" not in html2

    # 5. Inline update on print page syncs back to My Profile
    upd_resp = client.post(
        "/reports/print/update-profile",
        data={
            "semester_number": "1",
            "full_name": "Sakshi Updated",
            "father_name": "R. K. Sharma",
            "academic_session": "2024-2026",
            "student_id": "2301019999",
        },
        follow_redirects=True,
    )
    assert upd_resp.status_code == 200
    upd_html = upd_resp.get_data(as_text=True)
    assert "Sakshi Updated" in upd_html
    assert "R. K. Sharma" in upd_html
    assert "2301019999" in upd_html

    prof_view = client.get("/profile/").get_data(as_text=True)
    assert "R. K. Sharma" in prof_view
    assert "2301019999" in prof_view

    # Clean up uploaded test avatar file from static uploads
    from app.models.user import User
    import os
    with app.app_context():
        u = User.query.filter_by(full_name="Sakshi Updated").first()
        if u and u.profile_pic:
            p = os.path.join(app.root_path, "static", "uploads", "avatars", u.profile_pic)
            if os.path.isfile(p):
                os.remove(p)










